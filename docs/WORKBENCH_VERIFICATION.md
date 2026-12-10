# MySQL Workbench verification

**Interactive GUI status: PASS (manual demonstration, December 4).** The supplied manual verification record shows Workbench 26.10.0.1 connecting to MySQL 8.4.13 on December 4. The fresh verification script returned 11 tables, seven views, eight users, eight profiles, 24 subscriptions, 99 payments and 96 receipts. Visible Output entries were OK; the complete intermediate output was not captured. Independent GUI sessions 1777 and 1782 demonstrated payment 130, receipt 97 and the second session's Paid/duplicate result. The GUI wait duration was not measured; recorded separate two-connection tests establish the lock wait. Screenshots are in the private course report.

1. In Workbench, open a **Standard TCP/IP** connection to the running local MySQL server as the setup user who can create schemas, tables, views and triggers. This workspace's portable server uses `127.0.0.1:33416` and its private setup option file. On a standard installation the default port is `3306`.
2. Generate a fresh disposable verification script before each rehearsal. The previous December 4 fixture has already been used. The script contains schema setup, fictional seed data, queries and the final result summary. From the SubTrack root, use:

   ```powershell
   .\.venv\Scripts\python.exe scripts/prepare_workbench_check.py
   ```

3. In Workbench 26 choose **File → Open**, open the printed file, then choose **Run Script** (Ctrl+Enter). In legacy Workbench use the equivalent Execute All command. Leave the editor selection empty. Confirm the Action Output has no SQL errors and that the final grid reports MySQL 8.4.x, 11 base tables, seven views, eight users, eight profiles, 24 subscriptions, 99 payments and 96 receipts. The earlier grids contain the eight analytical results and two locking reads. Save one screenshot of the final grid and Action Output as GUI evidence.

For the GUI lock rehearsal, use this newly generated schema during the UTC month it was seeded. Follow [the two-session instructions](../sql/concurrency_demo/README.md). Use two independent connections and commit session A after B starts waiting. The CLI and application lock evidence already exists in [the test report](TEST_REPORT.md).

The generated file changes only the dedicated database name and appends a result summary. It creates a randomly named `subtrack_workbench_…` schema and leaves the existing `subtrack` schema outside the rehearsal.
