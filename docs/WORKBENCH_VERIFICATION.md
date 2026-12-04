# MySQL Workbench verification

**Status: NOT RUN in the GUI.** This Windows 10 workspace has MySQL Server and its command-line client, with no detected Workbench installation. Oracle's current Windows Workbench guide lists Windows 11 or Server 2022 and an installer requiring Administrator or Power User privileges. Use a supported defense laptop with Workbench already installed. The exact generated SQL below was run successfully through the official MySQL classic client for Phase 3. [Oracle Windows Workbench installation guide](https://dev.mysql.com/doc/workbench/en/wb-installing-windows.html)

1. In Workbench, open a **Standard TCP/IP** connection to the running local MySQL server as the setup user who can create schemas, tables, views and triggers. This workspace's portable server uses `127.0.0.1:33416` and its private setup option file. On a standard installation the default port is `3306`.
2. Use the fresh script already prepared in this workspace at `.local/subtrack_workbench_68490ee769c8.sql`. It contains schema setup, fictional seed data, queries and the final result summary. Copy that SQL file to the defense laptop if needed. To generate a replacement from the SubTrack root, including before any retry, use:

   ```powershell
   .\.venv\Scripts\python.exe scripts/prepare_workbench_check.py
   ```

3. In Workbench choose **File → Open SQL Script**, open the printed file, and click the lightning bolt that executes the entire script. Leave the editor selection empty. Confirm the Action Output has no SQL errors and that the final grid reports MySQL 8.4.x, 11 base tables, seven views, eight users, eight profiles, 24 subscriptions, 99 payments and 96 receipts. The earlier grids contain the eight analytical results and two locking reads. Save one screenshot of the final grid and Action Output as GUI evidence.

For the GUI lock rehearsal, use this newly generated schema during the UTC month it was seeded. Follow [the two-session instructions](../sql/concurrency_demo/README.md). Use two independent connections and commit session A after B starts waiting. The CLI and application lock evidence already exists in [the test report](TEST_REPORT.md).

The generated file changes only the dedicated database name and appends a result summary. It creates a randomly named `subtrack_workbench_…` schema and leaves the existing `subtrack` schema outside the rehearsal.
