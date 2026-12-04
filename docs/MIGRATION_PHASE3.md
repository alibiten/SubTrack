# Phase 3 local migration

Use this procedure for an existing Phase 2 SubTrack database. Fresh installations use `sql/01_schema_ddl.sql` and need no migration.

1. Stop the Streamlit app and pause other writes. Leave MySQL running. Put the setup account's MySQL client settings in a private option file under `.local`.
2. From the workspace root, take a logical backup to a fresh ignored directory. Adjust the MySQL client path and option file to match your installation. The commands below use MySQL programs on PATH.

   ```powershell
   $backupDir = New-Item -ItemType Directory ('.local/subtrack-backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
   $dump = Join-Path $backupDir.FullName 'subtrack-before.sql'
   mysql.exe --defaults-extra-file=.local/root.env --execute="SELECT VERSION()"
   mysqldump.exe --defaults-extra-file=.local/root.env --default-character-set=utf8mb4 --single-transaction --no-tablespaces --skip-add-drop-table --column-statistics=0 "--result-file=$dump" subtrack
   ```

   Check that the dump command succeeded and the file is nonempty. Keep it private. For rehearsal or recovery, restore the dump into a **new** database created with `utf8mb4_0900_ai_ci`. Run the migration on a restored copy before editing a valued database. Preserve the original database until recovery is verified.

3. Migrate the intended schema once verified. The script checks all existing text domains and reminder key collisions before its first DDL step. It stops on invalid data and does not normalize or delete it. It compares payment, receipt, counter, status history, user and retained reminder contents before and after.

   ```powershell
   .\.venv\Scripts\python.exe scripts/migrate_phase3.py --admin-config .local/root.env --schema subtrack
   ```

4. Confirm the preservation summary, then restart Streamlit. The schema-level ALTER statements commit individually in MySQL. If interrupted after a successful ALTER, keep the backup and rerun against the same target to finish the remaining steps. If recovery is needed, restore the dump to a new schema and point the app at that schema with appropriate grants.

## Legacy payments

A historical Paid row can retain a mid-period key or an old confirmation-time `paid_at`. The migration keeps both values verbatim along with amount, ID, receipt and status. The app searches the entire canonical date range under the subscription lock. A legacy Paid row anywhere in that range still blocks a new confirmation. A legacy Pending row can move to the canonical key as part of a successful confirmation if the canonical slot is free. Existing confirmed duplicates, if any, remain historical records and require a separate decision outside this migration.
