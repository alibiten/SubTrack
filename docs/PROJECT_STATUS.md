# Project status

Updated December 4, 2026, Europe/Istanbul.

## Phase 4 submission preparation

The [genuine external ChatGPT audit](SubTrack_Phase3_Independent_AI_Audit.md) is retained verbatim. The static audit passed, and its DDL hash matches the current SQL. The schema and application are frozen and match the audited archive byte-for-byte. Existing MySQL and Streamlit test evidence remains the runtime record.

The [submission checklist](SUBMISSION_CHECKLIST.md) covers the Workbench handoff, GitHub publication and collection of four original reflections. A fresh Workbench SQL file is ready in `.local/`. The GUI check remains NOT RUN. GitHub has no configured remote or publishing authorization. Keep the private backup, references, credentials, course identifiers and any identifiable reflection files outside the published repository.

The Phase 4 publication scan checked 63 candidate files for known local secrets, credential-shaped values, private reference names and non-example email addresses. It also checked Git exclusions and matched the two synthetic screenshots to the reviewed archive. The current Git author email still needs public-attribution approval or replacement with a noreply address before committing.

## Phase 3 release

The four targeted corrections are implemented. The backed-up local `subtrack` schema was migrated in place while Streamlit was stopped. Integrity checks confirmed all 99 payment rows and 96 receipt rows unchanged along with the sequence row, 29 status entries, nine users and 32 reminders. The private backup is under `.local/phase3-live-backup-…`. Streamlit restarted on port 8501. See the [migration procedure](MIGRATION_PHASE3.md) and [release test report](TEST_REPORT.md).

The final schema has 11 base tables, 49 base attributes, nine foreign keys and seven Views. The fresh database suite passed 11 cases, and the Streamlit suite passed five workflow groups. The current ERDs and exact final DDL are in the Phase 3 `SubTrack_Final_Review.zip`. The external audit was added to the workspace in Phase 4.

## Phase 2 handoff

Phase 2 prepared the original review snapshot. A fresh database suite, Streamlit workflow suite and native client execution of the generated Workbench check passed. The two ERDs reproduced byte-for-byte from the live schema. [Historical Phase 2 findings](INDEPENDENT_REVIEW_READINESS.md) document the 8-to-11 table justification and the original padded-value issue, which Phase 3 corrected.

## Current workspace

SubTrack is implemented in this local workspace. Git 2.54.0 is initialized on main with no remote. GitHub CLI was unavailable. Git Credential Manager was installed, but its GitHub account-list command did not verify authentication. The three source PDFs remain under the ignored references directory. Lab 2's ERD and Lab 3's rubric were visually inspected. The team-identifying source pages are private.

- Windows 10 build 19045. Python 3.12.14 in .venv, with a separately present Python 3.14.6. The Windows launcher alias was inaccessible inside the session, so the bundled Python 3.12 executable created the virtual environment.
- Portable MySQL Community Server 8.4.13 from Oracle's ZIP, checksum verified. No service installation. Port 33416 binds to 127.0.0.1, with X Protocol disabled. The data directory and local option file are under .local. MySQL Workbench was unavailable.
- Main local schema subtrack, plus uniquely named disposable schemas. The clean seed holds 326 rows. Eight analytical queries and the transaction example ran in Phase 3. The Phase 1 browser run verified data persistence across Streamlit processes. See TEST_REPORT.md.
- Local Streamlit app on 127.0.0.1:8501. Register a local account or use the fictional avery@example.test demo account with its generated password in the ignored .local/demo-password.txt. The demo is a catalogue administrator.

If the portable MySQL process was stopped, run it from this workspace in one PowerShell tab.

```powershell
& .\.local\mysql-8.4.13-winx64\bin\mysqld.exe --no-defaults "--datadir=$PWD/.local/mysql-data" --bind-address=127.0.0.1 --port=33416 --mysqlx=OFF --console
```

Run Streamlit in a second tab.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

## Submission gates

1. Run the prepared SQL in Workbench on the defense laptop and rehearse the two-session lock. Keep the real GUI evidence for the report.
2. Authorize the owner, visibility and publication of the separate SubTrack GitHub repository. Confirm grader access to the published URL.
3. Collect four individual paragraphs based on the preserved audit using REFLECTION_QUESTIONS.md. Ask the instructor to confirm the scope of email masking and internal numbering.
4. Assemble Squad_16_FinalReport.pdf when the published URL, original reflections and Workbench evidence are available. Submit it through the course channel and attend the live defense.

