"""Live verification. Creates and retains a uniquely named disposable schema."""
import argparse
import configparser
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
import os
from pathlib import Path
import re
import sys
from threading import Barrier, Event
from uuid import uuid4

import mysql.connector
from mysql.connector import Error

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--admin-config", required=True, help="MySQL option file with [client] credentials")
args = parser.parse_args()
cfg = configparser.ConfigParser(interpolation=None)
cfg.read(args.admin_config)
admin = dict(cfg["client"])
admin["port"] = int(admin.get("port", 3306))
admin["host"] = admin.get("host", "127.0.0.1")
schema = f"subtrack_test_{uuid4().hex[:10]}"
os.environ.update({f"SUBTRACK_DB_{k.upper()}": str(v) for k, v in admin.items()
                   if k in ("host", "port", "user", "password")})
os.environ["SUBTRACK_DB_NAME"] = schema

from app.database import connect, friendly_error, read, transaction
from app import service

TESTS = []


def test(function):
    TESTS.append(function)
    return function


def rejects(errno, call):
    try:
        call()
    except Error as exc:
        assert exc.errno == errno, (exc.errno, exc.msg)
        return exc
    raise AssertionError(f"Expected MySQL error {errno}")


def fail_action(call):
    try:
        call()
    except service.ActionError:
        return
    raise AssertionError("Expected an application rejection")


def change(sql, *values):
    with transaction() as cursor:
        cursor.execute(sql, values)
        return cursor.lastrowid


def single(sql, *values):
    return next(iter(read(sql, *values)[0].values()))


def run_sql(connection, filename):
    body = (ROOT / "sql" / filename).read_text(encoding="utf-8")
    body = re.sub(r"\bsubtrack\b", schema, body)
    with connection.cursor() as cursor:
        cursor.execute(body, map_results=True)
        return list(cursor.fetchsets())


def setup():
    with mysql.connector.connect(**admin) as connection:
        print(f"MySQL {connection.server_info}; disposable schema {schema}")
        run_sql(connection, "01_schema_ddl.sql")
        run_sql(connection, "02_data_seed.sql")
        print("PASS fresh DDL and seed")
        outputs = run_sql(connection, "03_business_queries.sql")
        analytical = [rows for _, rows in outputs if rows]
        assert len(analytical) == 10, len(analytical)
        assert all(analytical)
        print("PASS analytics Q01-Q08 plus two Q09 locking results; result row counts:",
              [len(rows) for rows in analytical])
    counts = {}
    for row in read("SHOW FULL TABLES WHERE Table_type='BASE TABLE'"):
        table_name = next(iter(row.values()))
        counts[table_name] = single(f"SELECT COUNT(*) FROM `{table_name}`")
    assert sum(counts.values()) >= 100
    print("Seed counts:", counts, "total:", sum(counts.values()))


@test
def registration_profile_and_login():
    token = uuid4().hex
    new_email = f"{token}@example.test"
    password = f"test-{token}"
    user = service.register(new_email, "Sample Account", password)
    assert service.login(new_email.upper(), password) == user
    assert service.login(new_email, "invalid password") is None
    assert service.login("' OR 1=1 --", password) is None
    assert service.profile(user)["full_name"] == "Sample Account"
    assert "password_hash" not in service.profile(user)
    assert service.mask_email(new_email) == f"{token[0]}***@e***"
    service.update_profile(user, "Edited Name")
    assert service.profile(user)["full_name"] == "Edited Name"
    duplicate = rejects(1062, lambda: service.register(new_email.upper(), "Duplicate", password))
    assert "already exists" in friendly_error(duplicate)
    rejects(1062, lambda: change("INSERT INTO UserProfiles VALUES (%s,'Second')", user))
    change("DELETE FROM Users WHERE user_id=%s", user)
    assert single("SELECT COUNT(*) FROM UserProfiles WHERE user_id=%s", user) == 0


@test
def registration_rolls_back_when_profile_insert_fails():
    change("""CREATE TRIGGER test_reject_profile BEFORE INSERT ON UserProfiles FOR EACH ROW
              SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Injected profile failure'""")
    try:
        rejects(1644, lambda: service.register("rollback@example.test", "Rollback", uuid4().hex))
        assert single("SELECT COUNT(*) FROM Users WHERE email='rollback@example.test'") == 0
    finally:
        change("DROP TRIGGER test_reject_profile")


@test
def constraints_and_catalogue_crud():
    fail_action(lambda: service.maintain_catalogue(2, "add_category", label="Blocked"))
    change("UPDATE Users SET catalogue_role='Admin' WHERE user_id=1")
    service.maintain_catalogue(1, "add_category", label="Test Category")
    category = single("SELECT category_id FROM Categories WHERE category_name='Test Category'")
    service.add_catalogue_entry(2, None, category, "Test Provider", "Basic", 5, "EUR", "Monthly")
    plan = next(row for row in service.catalog() if row["service_name"] == "Test Provider")
    service.maintain_catalogue(1, "update_plan", plan["plan_id"], "Updated", 6)
    assert single("SELECT standard_price FROM SubscriptionPlans WHERE plan_id=%s", plan["plan_id"]) == 6
    fk = rejects(1451, lambda: service.maintain_catalogue(1, "delete_service", plan["service_id"]))
    assert "in use" in friendly_error(fk)
    fk = rejects(1452, lambda: service.add_catalogue_entry(2, 999999, None, "", "Bad", 5, "EUR", "Monthly"))
    assert "no longer exists" in friendly_error(fk)
    service.maintain_catalogue(1, "delete_plan", plan["plan_id"])
    service.maintain_catalogue(1, "delete_service", plan["service_id"])
    service.maintain_catalogue(1, "delete_category", category)
    assert single("SELECT COUNT(*) FROM Categories WHERE category_id=%s", category) == 0
    for sql in (
        "UPDATE SubscriptionPlans SET standard_price=-1 WHERE plan_id=1",
        "UPDATE SubscriptionPlans SET billing_cycle='Daily' WHERE plan_id=1",
        "UPDATE SubscriptionPlans SET currency='123' WHERE plan_id=1",
        "UPDATE UserSubscriptions SET next_renewal_at=start_at WHERE subscription_id=1",
        "INSERT INTO SubscriptionStatusHistory (subscription_id,new_status) VALUES (1,'Unknown')",
        "INSERT INTO Payments (subscription_id,billing_period_start,amount,currency,payment_status) VALUES (1,'2000-01-01',1,'EUR','Paid')",
    ):
        rejects(3819, lambda: change(sql))


@test
def exact_sql_domains_and_single_type_reminders():
    cases = (
        (("Subscriber", "Admin"), "UPDATE Users SET catalogue_role=%s WHERE user_id=1", ()),
        (("Monthly", "Yearly"),
         "UPDATE SubscriptionPlans SET plan_name='Cycle integrity probe',billing_cycle=%s WHERE plan_id=1", ()),
        (service.STATUSES, "INSERT INTO SubscriptionStatusHistory (subscription_id,new_status) VALUES (1,%s)", ()),
        (("Pending", "Paid", "Failed"),
         """INSERT INTO Payments (subscription_id,billing_period_start,amount,currency,payment_status,paid_at)
            VALUES (1,'2000-01-01',0,'EUR',%s,%s)""", ("Paid",)),
        (("Pending", "Sent", "Failed", "Cancelled"),
         """INSERT INTO Notifications (subscription_id,renewal_at,status,sent_at)
            VALUES (1,'2000-01-02',%s,%s)""", ("Sent",)),
    )
    with connect() as connection, connection.cursor() as cursor:
        for values, sql, timestamp_for in cases:
            for value in values:
                extra = (datetime(2000, 1, 1) if value in timestamp_for else None,) if timestamp_for else ()
                try:
                    cursor.execute(sql, (value, *extra))
                finally:
                    connection.rollback()
                for bad in (f" {value}", f"{value} ", value.lower()):
                    try:
                        rejects(3819, lambda: cursor.execute(sql, (bad, *extra)))
                    finally:
                        connection.rollback()
    assert single("""SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE()
                     AND table_name='Notifications' AND column_name='notification_type'""") == 0
    rejects(3819, lambda: change("UPDATE UserSubscriptions SET marked_as_unused=2 WHERE subscription_id=1"))
    rejects(3819, lambda: change("UPDATE ReceiptSequence SET sequence_id=2 WHERE sequence_id=1"))
    print("  Checked 15 canonical values and 45 leading-space, trailing-space and lowercase variants.")


@test
def duplicate_subscription_and_initial_history_rollback():
    now = datetime.now(UTC).replace(tzinfo=None)
    args = (1, 1, now, now + timedelta(days=30), 120, "TRY")
    assert service.add_subscription(*args) is None
    sid = service.add_subscription(*args, allow_duplicate=True)
    assert single("SELECT current_status FROM v_current_subscription_status WHERE subscription_id=%s", sid) == "Active"
    assert single("SELECT COUNT(*) FROM SubscriptionStatusHistory WHERE subscription_id=%s", sid) == 1
    count = single("SELECT COUNT(*) FROM UserSubscriptions")
    change("""CREATE TRIGGER test_reject_reminder BEFORE INSERT ON Notifications FOR EACH ROW
              SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Injected reminder failure'""")
    try:
        rejects(1644, lambda: service.add_subscription(*args, allow_duplicate=True))
        assert single("SELECT COUNT(*) FROM UserSubscriptions") == count
        assert single("""SELECT COUNT(*) FROM SubscriptionStatusHistory h LEFT JOIN UserSubscriptions us
                         USING (subscription_id) WHERE us.subscription_id IS NULL""") == 0
    finally:
        change("DROP TRIGGER test_reject_reminder")


@test
def status_ties_unused_due_reminders_and_cancel():
    now = datetime.now(UTC).replace(tzinfo=None)
    sid = service.add_subscription(1, 2, now - timedelta(days=10), now + timedelta(hours=5), 33, "USD")
    latest = single("SELECT changed_at FROM v_current_subscription_status WHERE subscription_id=%s", sid)
    change("INSERT INTO SubscriptionStatusHistory (subscription_id,new_status,changed_at) VALUES (%s,'Paused',%s)", sid, latest)
    assert single("SELECT current_status FROM v_current_subscription_status WHERE subscription_id=%s", sid) == "Paused"
    original_renewal = now + timedelta(hours=5)
    renewal = now + timedelta(hours=6)
    service.update_subscription(1, sid, renewal, 33, "USD", True, "Active")
    assert single("SELECT current_status FROM v_current_subscription_status WHERE subscription_id=%s", sid) == "Active"
    assert single("SELECT COUNT(*) FROM v_active_unused_subscriptions WHERE subscription_id=%s", sid) == 1
    assert single("SELECT status FROM Notifications WHERE subscription_id=%s AND renewal_at=%s", sid, original_renewal) == "Cancelled"
    reminder = next(row for row in service.refresh_reminders(1) if row["subscription_id"] == sid)
    assert reminder["scheduled_at"] == renewal - timedelta(hours=24)
    assert reminder["sent_at"] and reminder["marked_as_unused"] and reminder["status"] == "Sent"
    assert len([row for row in service.refresh_reminders(1) if row["subscription_id"] == sid]) == 1
    rejects(1062, lambda: change("INSERT INTO Notifications (subscription_id,renewal_at) VALUES (%s,%s)", sid, renewal))
    assert service.confirm_payment(1, sid, now.date(), 33, "USD", now.date())[0] == "confirmed"
    payment = service.payment_history(1, sid)
    new_renewal = renewal + timedelta(days=7)
    service.update_subscription(1, sid, new_renewal, 33, "USD", True, "Active")
    service.update_subscription(1, sid, new_renewal, 33, "USD", True, "Cancelled")
    assert single("SELECT current_status FROM v_current_subscription_status WHERE subscription_id=%s", sid) == "Cancelled"
    assert single("SELECT status FROM Notifications WHERE subscription_id=%s AND renewal_at=%s", sid, new_renewal) == "Cancelled"
    assert single("SELECT status FROM Notifications WHERE subscription_id=%s AND renewal_at=%s", sid, renewal) == "Sent"
    assert service.payment_history(1, sid) == payment
    fail_action(lambda: service.update_subscription(1, sid, new_renewal, 33, "USD", True, "Active"))
    rejects(1451, lambda: change("DELETE FROM UserSubscriptions WHERE subscription_id=%s", sid))


@test
def status_rollback_and_ownership():
    sub = read("SELECT * FROM v_subscription_details WHERE subscription_id=9")[0]
    count = single("SELECT COUNT(*) FROM SubscriptionStatusHistory WHERE subscription_id=9")
    change("""CREATE TRIGGER test_reject_reminder_update BEFORE UPDATE ON Notifications FOR EACH ROW
              SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Injected cancellation failure'""")
    try:
        rejects(1644, lambda: service.update_subscription(1, 9, sub["next_renewal_at"], 12, "USD", True, "Cancelled"))
    finally:
        change("DROP TRIGGER test_reject_reminder_update")
    assert read("SELECT * FROM v_subscription_details WHERE subscription_id=9")[0] == sub
    assert single("SELECT COUNT(*) FROM SubscriptionStatusHistory WHERE subscription_id=9") == count
    fail_action(lambda: service.update_subscription(2, 1, sub["next_renewal_at"], 12, "USD", True, "Cancelled"))
    period = datetime.now(UTC).date()
    assert service.confirm_payment(2, 1, period, 99, "EUR", period) == ("unauthorized", None)
    assert service.payment_history(2, 1) == []
    assert single("SELECT payment_status FROM Payments WHERE subscription_id=1 AND billing_period_start=%s", period.replace(day=1)) == "Pending"


@test
def concurrent_payment_confirmation():
    period = datetime.now(UTC).date()
    ready = Barrier(3)
    finished = Event()

    def confirm(amount):
        ready.wait(timeout=10)
        try:
            return (amount, service.confirm_payment(1, 1, period, amount, "EUR", period))
        finally:
            finished.set()

    # A third connection holds the parent row to force overlap between both attempts.
    with ThreadPoolExecutor(max_workers=2) as workers:
        with transaction() as blocker:
            blocker.execute("SELECT subscription_id FROM UserSubscriptions WHERE subscription_id=1 FOR UPDATE")
            blocker.fetchone()
            future_a = workers.submit(confirm, 19)
            future_b = workers.submit(confirm, 23)
            ready.wait(timeout=10)
            assert not finished.wait(timeout=0.4), "A confirmation escaped the held lock"
        results = [future_a.result(timeout=15), future_b.result(timeout=15)]
    assert sorted(result[0] for _, result in results) == ["confirmed", "duplicate"], results
    amount, (_, receipt) = next(item for item in results if item[1][0] == "confirmed")
    paid = [row for row in service.payment_history(1, 1) if row["billing_period_start"] == period.replace(day=1)]
    assert len(paid) == 1 and paid[0]["amount"] == amount and paid[0]["currency"] == "EUR"
    assert paid[0]["payment_status"] == "Paid" and paid[0]["paid_at"] and paid[0]["receipt_number"] == receipt
    rejects(1644, lambda: change("UPDATE Payments SET amount=1 WHERE payment_id=%s", paid[0]["payment_id"]))
    rejects(1062, lambda: change("""INSERT INTO Payments (subscription_id,billing_period_start,amount,currency)
                                   VALUES (1,%s,0,'USD')""", period.replace(day=1)))
    print("  Both requests waited on the held lock. Race results:", results)


@test
def receipt_and_confirmation_rollback():
    period = datetime.now(UTC).date()
    pending = service.payment_history(2, 2)
    counter = single("SELECT next_number FROM ReceiptSequence")
    change("""CREATE TRIGGER test_reject_counter BEFORE UPDATE ON ReceiptSequence FOR EACH ROW
              SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Injected counter failure after receipt insert'""")
    try:
        assert service.confirm_payment(2, 2, period, 29, "TRY", period) == ("failure", None)
    finally:
        change("DROP TRIGGER test_reject_counter")
    assert service.payment_history(2, 2) == pending
    assert single("SELECT COUNT(*) FROM PaymentReceipts WHERE receipt_number=%s", counter) == 0
    assert single("SELECT next_number FROM ReceiptSequence") == counter
    assert service.confirm_payment(2, 2, period, 29, "TRY", period) == ("confirmed", counter)
    change("UPDATE PaymentReceipts SET voided_at=UTC_TIMESTAMP(6) WHERE receipt_number=%s", counter)
    rejects(1644, lambda: change("DELETE FROM PaymentReceipts WHERE receipt_number=%s", counter))
    numbers = [row["receipt_number"] for row in read("SELECT receipt_number FROM PaymentReceipts ORDER BY receipt_number")]
    assert numbers == list(range(1, len(numbers) + 1))


@test
def canonical_periods_actual_date_and_legacy_keys():
    today = datetime.now(UTC).date()
    month_end = date(2024, 1, 31)
    leap_day = date(2024, 2, 29)
    march_end = date(2024, 3, 31)
    actual = date(2024, 3, 2)
    assert service.billing_period_bounds(month_end, "Monthly", leap_day) == (leap_day, march_end)
    assert service.billing_period_bounds(month_end, "Monthly", date(2024, 3, 30)) == (leap_day, march_end)
    assert service.billing_period_bounds(month_end, "Monthly", march_end) == (march_end, date(2024, 4, 30))
    assert service.billing_period_bounds(leap_day, "Yearly", date(2025, 2, 27)) == (leap_day, date(2025, 2, 28))
    assert service.billing_period_bounds(leap_day, "Yearly", date(2025, 2, 28)) == (
        date(2025, 2, 28), date(2026, 2, 28))
    assert service.billing_period_bounds(leap_day, "Yearly", date(2028, 2, 28))[1] == date(2028, 2, 29)
    monthly = service.add_subscription(5, 1, datetime(2024, 1, 31), datetime(2024, 2, 29), 7, "GBP")
    assert service.confirm_payment(5, monthly, leap_day, 7, "GBP", date(2024, 1, 30))[0] == "invalid_paid_date"
    assert service.confirm_payment(5, monthly, leap_day, 7, "GBP", today + timedelta(days=1))[0] == "invalid_paid_date"
    assert service.payment_history(5, monthly) == []
    # Two independent app calls select different dates in the same clamped period.
    with ThreadPoolExecutor(max_workers=2) as workers:
        requests = [workers.submit(service.confirm_payment, 5, monthly, day, 7, "GBP", actual)
                    for day in (leap_day, date(2024, 3, 30))]
        outcomes = sorted(result.result(timeout=15)[0] for result in requests)
    assert outcomes == ["confirmed", "duplicate"], outcomes
    payment, = service.payment_history(5, monthly)
    assert payment["billing_period_start"] == leap_day
    assert payment["paid_at"] == datetime(2024, 3, 2)
    assert payment["issued_at"].date() == today
    assert single("""SELECT confirmed_total FROM v_monthly_confirmed_spending
                     WHERE user_id=5 AND currency='GBP' AND spending_month=202403""") == Decimal("7")
    assert single("""SELECT SUM(confirmed_total) FROM v_category_confirmed_spending
                     WHERE user_id=5 AND currency='GBP' AND spending_year=2024""") == Decimal("7")

    change("""INSERT INTO Payments (subscription_id,billing_period_start,amount,currency,payment_status,paid_at)
              VALUES (%s,'2024-04-10',11,'GBP','Paid','2024-04-10')""", monthly)
    legacy = service.payment_history(5, monthly)
    assert service.confirm_payment(5, monthly, march_end, 15, "GBP", actual)[0] == "duplicate"
    assert service.payment_history(5, monthly) == legacy

    yearly = service.add_subscription(5, 2, datetime(2024, 2, 29), datetime(2025, 2, 28), 9, "EUR")
    pending_id = change("""INSERT INTO Payments (subscription_id,billing_period_start,amount,currency)
                           VALUES (%s,'2025-03-01',9,'EUR')""", yearly)
    assert service.confirm_payment(5, yearly, date(2025, 3, 2), 10, "EUR", date(2025, 3, 2))[0] == "confirmed"
    renewed, = service.payment_history(5, yearly)
    assert renewed["payment_id"] == pending_id and renewed["billing_period_start"] == date(2025, 2, 28)
    assert service.confirm_payment(5, yearly, date(2026, 2, 27), 10, "EUR", today)[0] == "duplicate"
    assert service.confirm_payment(5, yearly, date(2026, 2, 28), 10, "EUR", today)[0] == "confirmed"
    print("  Different dates in the clamped February period:", outcomes)


@test
def reconnect_and_confirmed_dashboard_views():
    with connect() as first, connect() as second:
        assert first.connection_id != second.connection_id
    month = datetime.now(UTC).year * 100 + datetime.now(UTC).month
    assert single("""SELECT confirmed_total FROM v_monthly_confirmed_spending
                     WHERE user_id=2 AND currency='TRY' AND spending_month=%s""", month) == Decimal("29.00")
    assert single("SELECT COUNT(*) FROM v_category_confirmed_spending") > 0
    assert single("SELECT COUNT(*) FROM v_upcoming_renewals") > 0
    assert single("SELECT COUNT(*) FROM v_active_unused_subscriptions") > 0
    assert service.payment_history(2, 2)[0]["voided_at"] is not None


if __name__ == "__main__":
    setup()
    for procedure in TESTS:
        procedure()
        print(f"PASS {procedure.__name__}")
    print(f"PASS {len(TESTS)} integration cases; schema retained for inspection: {schema}")
