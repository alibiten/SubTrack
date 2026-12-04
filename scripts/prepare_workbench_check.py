"""Generate a single Workbench script for a new, disposable SubTrack schema."""
from pathlib import Path
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
schema = f"subtrack_workbench_{uuid4().hex[:12]}"
scripts = (
    "01_schema_ddl.sql",
    "02_data_seed.sql",
    "03_business_queries.sql",
)
parts = [
    (ROOT / "sql" / script).read_text(encoding="utf-8")
    .replace("CREATE DATABASE IF NOT EXISTS subtrack ", f"CREATE DATABASE {schema} ")
    .replace("USE subtrack;", f"USE {schema};")
    for script in scripts
]
parts.append(f"""
SELECT DATABASE() AS disposable_schema, VERSION() AS server_version,
       (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()
         AND table_type='BASE TABLE') AS base_tables,
       (SELECT COUNT(*) FROM information_schema.views WHERE table_schema=DATABASE()) AS views,
       (SELECT COUNT(*) FROM Users) AS users,
       (SELECT COUNT(*) FROM UserProfiles) AS profiles,
       (SELECT COUNT(*) FROM UserSubscriptions) AS subscriptions,
       (SELECT COUNT(*) FROM Payments) AS payments,
       (SELECT COUNT(*) FROM PaymentReceipts) AS receipts;
""")
destination = ROOT / ".local" / f"{schema}.sql"
destination.parent.mkdir(exist_ok=True)
destination.write_text("\n\n".join(parts), encoding="utf-8")
print(destination)
