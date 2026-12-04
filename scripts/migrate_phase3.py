"""Upgrade a local Phase 2 SubTrack schema without changing financial records."""
import argparse
import configparser
from hashlib import sha256
from pathlib import Path
import re

import mysql.connector

ROOT = Path(__file__).resolve().parents[1]
COLLATION = "utf8mb4_0900_bin"

DOMAINS = (
    ("Users", "catalogue_role", 16, "Subscriber", "ck_catalogue_role", ("Subscriber", "Admin")),
    ("SubscriptionPlans", "billing_cycle", 10, None, "ck_billing_cycle", ("Monthly", "Yearly")),
    ("SubscriptionStatusHistory", "new_status", 12, None, "ck_lifecycle_status",
     ("Active", "Paused", "Cancelled", "Expired")),
    ("Payments", "payment_status", 10, "Pending", "ck_payment_status", ("Pending", "Paid", "Failed")),
    ("Notifications", "status", 12, "Pending", "ck_reminder_status", ("Pending", "Sent", "Failed", "Cancelled")),
)
PAID_CHECK = """CONSTRAINT ck_paid_timestamp CHECK (
    (payment_status = 'Paid' AND paid_at IS NOT NULL AND paid_at >= '1000-01-01')
    OR (payment_status <> 'Paid' AND paid_at IS NULL)
)"""
SENT_CHECK = """CONSTRAINT ck_sent_timestamp CHECK (
    (status = 'Sent' AND sent_at IS NOT NULL) OR (status <> 'Sent' AND sent_at IS NULL)
)"""


def scalar(cursor, sql, params=()):
    cursor.execute(sql, params)
    return cursor.fetchone()[0]


def protected_snapshot(cursor):
    statements = (
        "SELECT * FROM Payments ORDER BY payment_id",
        "SELECT * FROM PaymentReceipts ORDER BY receipt_number",
        "SELECT * FROM ReceiptSequence ORDER BY sequence_id",
        "SELECT * FROM SubscriptionStatusHistory ORDER BY history_id",
        "SELECT * FROM Users ORDER BY user_id",
        "SELECT notification_id,subscription_id,renewal_at,sent_at,status FROM Notifications ORDER BY notification_id",
    )
    result = []
    for sql in statements:
        cursor.execute(sql)
        digest = sha256()
        count = 0
        for row in cursor:
            digest.update(repr(row).encode("utf-8") + b"\n")
            count += 1
        result.append((count, digest.hexdigest()))
    return result


def upgrade(cursor):
    cursor.execute("""SELECT LOWER(table_name),column_name,collation_name
                      FROM information_schema.columns WHERE table_schema=DATABASE()""")
    collations = {(table, column): collation for table, column, collation in cursor.fetchall()}
    has_type = ("notifications", "notification_type") in collations
    cursor.execute("""SELECT LOWER(table_name),constraint_name FROM information_schema.table_constraints
                      WHERE table_schema=DATABASE() AND constraint_type='CHECK'""")
    checks = set(cursor.fetchall())

    for table, column, _, _, _, values in DOMAINS:
        placeholders = ",".join(["%s"] * len(values))
        count = scalar(cursor, f"""SELECT COUNT(*) FROM {table}
            WHERE CAST({column} AS CHAR CHARACTER SET utf8mb4) COLLATE {COLLATION}
                  NOT IN ({placeholders})""", values)
        if count:
            raise SystemExit(f"Migration stopped before DDL: {table}.{column} has {count} noncanonical rows.")

    if has_type:
        groups = scalar(cursor, """SELECT COUNT(*) FROM (
            SELECT subscription_id,renewal_at FROM Notifications
            GROUP BY subscription_id,renewal_at HAVING COUNT(*)>1
        ) AS collisions""")
        if groups:
            raise SystemExit(f"Migration stopped before DDL: {groups} reminder key collisions.")

    before = protected_snapshot(cursor)
    for table, column, length, default, check, values in DOMAINS:
        existing = (table.lower(), check) in checks
        if collations[(table.lower(), column)] == COLLATION and existing and not (table == "Notifications" and has_type):
            continue
        drop = [f"DROP CHECK {check}"] if existing else []
        add = [f"ADD CONSTRAINT {check} CHECK ({column} IN ({','.join(repr(value) for value in values)}))"]
        if table == "Payments":
            drop.append("DROP CHECK ck_paid_timestamp")
            add.append("ADD " + PAID_CHECK)
        elif table == "Notifications":
            drop.append("DROP CHECK ck_sent_timestamp")
            add.append("ADD " + SENT_CHECK)
            if has_type:
                drop += ["DROP CHECK ck_reminder_type", "DROP INDEX uq_reminder_identity", "DROP COLUMN notification_type"]
                add.append("ADD CONSTRAINT uq_reminder_identity UNIQUE (subscription_id,renewal_at)")
        default_sql = f" DEFAULT '{default}'" if default else ""
        modify = f"MODIFY COLUMN {column} VARCHAR({length}) COLLATE {COLLATION} NOT NULL{default_sql}"
        cursor.execute(f"ALTER TABLE {table} " + ", ".join([*drop, modify, *add]))
        print(f"Upgraded {table}.")

    ddl = (ROOT / "sql" / "01_schema_ddl.sql").read_text(encoding="utf-8")
    view = "CREATE SQL SECURITY INVOKER VIEW v_reminder_schedule AS"
    definition = ddl.split(view, 1)[1].split(";", 1)[0]
    cursor.execute(view.replace("CREATE ", "CREATE OR REPLACE ", 1) + definition)

    after = protected_snapshot(cursor)
    if before != after:
        raise SystemExit("Verification failed: protected row snapshots diverged. Retain the backup and inspect.")
    counts = [count for count, _ in after]
    print(f"PASS unchanged rows including payments={counts[0]}, receipts={counts[1]}, "
          f"sequence={counts[2]}, status entries={counts[3]}, users={counts[4]}, reminders={counts[5]}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admin-config", required=True)
    parser.add_argument("--schema", default="subtrack")
    args = parser.parse_args()
    if not re.fullmatch(r"subtrack(?:_[a-z0-9_]+)?", args.schema):
        parser.error("Use the SubTrack database or an explicitly named SubTrack test schema.")
    config = configparser.ConfigParser(interpolation=None)
    with open(args.admin_config, encoding="utf-8") as stream:
        config.read_file(stream)
    options = config["client"]
    host = options.get("host", "127.0.0.1")
    if host not in ("127.0.0.1", "localhost", "::1"):
        parser.error("This migration supports only the local MySQL server.")
    with mysql.connector.connect(host=host, port=options.getint("port", 3306), user=options["user"],
                                 password=options["password"], database=args.schema,
                                 time_zone="+00:00", autocommit=True) as connection:
        print(f"MySQL {connection.server_info}; migrating {args.schema}")
        with connection.cursor() as cursor:
            upgrade(cursor)


if __name__ == "__main__":
    main()
