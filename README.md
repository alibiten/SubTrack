# SubTrack

SubTrack is a Database Systems I project. It tracks personal subscriptions, upcoming renewals, explicitly confirmed payments and spending by currency in a local Streamlit app backed by MySQL.

- [Physical ERD](docs/erd/SubTrack-physical.svg) and [editable Draw.io](docs/erd/SubTrack-physical.drawio)
- [Business rules](docs/BUSINESS_RULES.md), [grading matrix](docs/REQUIREMENTS_MATRIX.md) and [verification](docs/TEST_REPORT.md)
- [Project status](docs/PROJECT_STATUS.md) and [submission checklist](docs/SUBMISSION_CHECKLIST.md)

## Windows setup

Use Python 3.12, MySQL Community Server 8.4 and MySQL Workbench. Start a local MySQL server listening on loopback. Use a dedicated MySQL account for the app. MySQL data survives app exit and restart.

1. Open this repository's root in PowerShell. Configure the virtual environment.

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

   If Windows' Python launcher is unavailable, invoke the Python 3.12 executable by its absolute path with `-m venv .venv`.

2. On a fresh project database, run [01_schema_ddl.sql](sql/01_schema_ddl.sql) and optionally [02_data_seed.sql](sql/02_data_seed.sql) in MySQL Workbench under a setup account. The seed is for a fresh schema and only uses fictional data. For command-line setup, run the following from the repository root, with the MySQL client on PATH and your actual local port.

   ```powershell
   mysql.exe --host=127.0.0.1 --port=3306 --user=root --password --default-character-set=utf8mb4 --execute="SOURCE sql/01_schema_ddl.sql"
   mysql.exe --host=127.0.0.1 --port=3306 --user=root --password --default-character-set=utf8mb4 --execute="SOURCE sql/02_data_seed.sql"
   mysql.exe --host=127.0.0.1 --port=3306 --user=root --password --default-character-set=utf8mb4 --execute="SOURCE sql/03_business_queries.sql"
   ```

   Run the first command for a fresh setup. The second loads the optional fictional seed, and the third runs the analytical queries. To start with an empty catalogue, omit the seed and promote a registered account to administrator after first launch.

3. Create the app database account as the setup administrator. MySQL returns a generated password on the first statement. Create a local `.env` using the names below. Set the correct server port and enter the generated password privately.

   ```sql
   CREATE USER 'subtrack_app'@'127.0.0.1' IDENTIFIED BY RANDOM PASSWORD;
   GRANT SELECT, INSERT, UPDATE, DELETE ON subtrack.* TO 'subtrack_app'@'127.0.0.1';
   ```

   ```dotenv
   SUBTRACK_DB_HOST=127.0.0.1
   SUBTRACK_DB_PORT=3306
   SUBTRACK_DB_NAME=subtrack
   SUBTRACK_DB_USER=subtrack_app
   SUBTRACK_DB_PASSWORD=
   ```

   Run DDL as a setup user and use the app account only from the local app. The app authorizes users in Python and needs access to the tables underlying its INVOKER Views.

4. Launch from the root and visit [the local app](http://127.0.0.1:8501).

   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
   ```

   Register a fresh account. To showcase the dataset, activate a disabled synthetic account with a password entered interactively. The optional admin flag grants catalogue maintenance. Run this command only as the local project operator.

   ```powershell
   .\.venv\Scripts\python.exe scripts/configure_demo.py avery@example.test --activate-seed --admin
   ```

   For an already registered user, pass their email and `--admin` without `--activate-seed`, then sign out and back in. Account passwords are Argon2id hashes. Users may add missing services and plans under an existing category. Admins may create categories, rename category/service/plan names, update plan prices and safely delete catalogue rows with no dependents.

## Demo behavior

For an existing Phase 2 database, follow the [backup and migration procedure](docs/MIGRATION_PHASE3.md) before launching the updated app.

Track a plan using its catalogue terms or your agreed price and currency. A duplicate warning requires a separate confirmation. Subscription status is an append-only history. Cancelled subscriptions are archived, preserving payments and status records. Marking an active subscription unused keeps it active.

The Overview displays projected renewals for the next 30 days, confirmed spending and in-app reminders. Opening or refreshing the Overview during the 24 hours before renewal makes a due reminder visible. Closing the app during that window may cause a reminder to be missed. Renewals are maintained manually. For a payment, choose an existing Pending row or enter any date in its billing period, then enter the date you actually paid. The original subscription start and Monthly/Yearly cycle determine the billing period. Its boundary clamps to the last day of a short month and returns to the original day when possible. Only one payment can be confirmed for that period in the app.

Reports group by the actual payment date entered for new confirmations. The receipt records its own issuance time. Actual dates must be between the subscription start date and today in UTC. Existing confirmed payments retain their original recorded dates, including Phase 2 confirmation-time dates. Pending and projected amounts are excluded from confirmed spending.

## Reproduce verification

Run the integration runner with a local MySQL setup account that can create schemas and triggers. Supply an ignored client option file with a `[client]` section containing host, port, user and password. Create the `.local` directory for the option file if needed. The runner creates a randomly named `subtrack_test_…` schema and retains it for inspection. It never drops an existing database.

```powershell
.\.venv\Scripts\python.exe tests/mysql_integration.py --admin-config .local/root.env
.\.venv\Scripts\python.exe scripts/generate_erd.py
```

To run the Streamlit integration suite, use the disposable schema printed by the MySQL runner.

```powershell
.\.venv\Scripts\python.exe tests/streamlit_integration.py --admin-config .local/root.env --schema "subtrack_test_REPLACE_ME"
```

Replace `subtrack_test_REPLACE_ME` with the schema name from that run.

For Workbench rehearsal, the runner leaves subscription 3's due Pending payment intact. See the [two-session script](sql/concurrency_demo/README.md). Use a separate fresh fixture for each committed rehearsal.

For a single-run Workbench check against a fresh schema, use the [exact verification procedure](docs/WORKBENCH_VERIFICATION.md).

## Repository

`app/` contains the Streamlit entry point, parameterized database access and transactional use cases. `sql/` contains the schema, seed and analytics. `docs/` contains the rubric matrix, ERD, report material and observed evidence. Private reports, credentials and rehearsal materials stay local. The public screenshots use synthetic data and document an earlier UI verification. [Browser evidence](docs/evidence/browser.txt)
