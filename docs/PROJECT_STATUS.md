# Project status

Updated December 11, 2026, Europe/Istanbul.

## Final report and manual verification

The supplied manual verification record shows Workbench 26.10.0.1 connecting to MySQL 8.4.13 on December 4. The fresh verification script returned 11 tables, seven views, eight users, eight profiles, 24 subscriptions, 99 payments and 96 receipts. Visible Output entries were OK; the complete intermediate output was not captured. Independent GUI sessions 1777 and 1782 demonstrated payment 130, receipt 97 and the second session's Paid/duplicate result. The GUI wait duration was not measured; recorded separate two-connection tests establish the lock wait. Screenshots are in the private course report.

The squad representative confirmed that all four members reviewed and approved their individual audit critiques. The private report includes the four paragraphs. The final report has been assembled, but course submission and the live defense have not yet been confirmed. The instructor has not confirmed whether email masking and internal receipt numbering satisfy the full privacy and legal-numbering rubric. The application and DDL are unchanged.

## Phase 5 publication and Workbench

[SubTrack is public on GitHub](https://github.com/alibiten/SubTrack). An anonymous API call and clean clone verified public access, the default branch and the contents. The first published commit `31dad37cb8068a5d3adfa53341776e9f7518c9b7` uses the authenticated account's GitHub noreply address for both author and committer. The local repository had no earlier commits. The published history and candidate files were screened for known credentials and private records. The frozen application and DDL still match the audited archive. [Publication evidence](evidence/phase5-publication.txt)

Oracle-signed MySQL Workbench 8.0.47 installed and launched. Its scripting engine passed the prepared SQL and the two-session lock test on a separate loopback MySQL 8.4.13 instance. The interactive SQL Editor and screenshot were not verified. The Windows Computer Use native pipe was unavailable and the automated SQL Editor connection did not open. The native-client run independently verified the prepared SQL, the lock and unchanged application financial records. [Workbench evidence](evidence/phase5-workbench-scripting.txt) · [Native verification](evidence/phase5-native-lock.txt)

## Phase 4 submission preparation

The [genuine external ChatGPT audit](SubTrack_Phase3_Independent_AI_Audit.md) is retained verbatim. The static audit passed, and its DDL hash matches the current SQL. The schema and application are frozen and match the audited archive byte-for-byte. Existing MySQL and Streamlit test evidence remains the runtime record.

The [submission checklist](SUBMISSION_CHECKLIST.md) covers the Workbench handoff and collection of four original reflections. Phase 4 prepared an unused Workbench SQL file in `.local/`; Phase 5 published GitHub. Keep the private backup, references, credentials, course identifiers and any identifiable reflection files outside the published repository.

The Phase 4 publication scan checked 63 candidate files for known local secrets, credential-shaped values, private reference names and non-example email addresses. It also checked Git exclusions and matched the two synthetic screenshots to the reviewed archive. Phase 5 published commits under the authenticated account's GitHub noreply identity.

## Phase 3 release

The four targeted corrections are implemented. The backed-up local `subtrack` schema was migrated in place while Streamlit was stopped. Integrity checks confirmed all 99 payment rows and 96 receipt rows unchanged along with the sequence row, 29 status entries, nine users and 32 reminders. The private backup is under `.local/phase3-live-backup-…`. Streamlit restarted on port 8501. See the [migration procedure](MIGRATION_PHASE3.md) and [release test report](TEST_REPORT.md).

The final schema has 11 base tables, 49 base attributes, nine foreign keys and seven Views. The fresh database suite passed 11 cases, and the Streamlit suite passed five workflow groups. The current ERDs and exact final DDL are in the Phase 3 `SubTrack_Final_Review.zip`. The external audit was added to the workspace in Phase 4.

## Phase 2 handoff

Phase 2 prepared the original review snapshot. A fresh database suite, Streamlit workflow suite and native client execution of the generated Workbench check passed. The two ERDs reproduced byte-for-byte from the live schema. [Historical Phase 2 findings](INDEPENDENT_REVIEW_READINESS.md) document the 8-to-11 table justification and the original padded-value issue, which Phase 3 corrected.

## Current workspace

SubTrack is implemented in this workspace. Git 2.54.0 tracks `main` and its authorized public remote. The three source PDFs remain under the ignored references directory. The team-identifying source pages are private.

- Windows 10 build 19045. Python 3.12.14 in .venv, with a separately present Python 3.14.6. The Windows launcher alias was inaccessible inside the session, so the bundled Python 3.12 executable created the virtual environment.
- Portable MySQL Community Server 8.4.13 from Oracle's ZIP, checksum verified. No service installation. Port 33416 binds to 127.0.0.1, with X Protocol disabled. The data directory and local option file are under .local. Workbench 8.0.47 was installed for the historical scripting check; Workbench 26.10.0.1 was used for the successful manual GUI check.
- Main local schema subtrack, plus uniquely named disposable schemas. The clean seed holds 326 rows. Eight analytical queries and the transaction example ran in Phase 3. The Phase 1 browser run verified data persistence across Streamlit processes. See TEST_REPORT.md.
- Local Streamlit app configured for 127.0.0.1:8501. Register a local account or use the fictional avery@example.test demo account with its generated password in the ignored .local/demo-password.txt. The demo is a catalogue administrator.

If the portable MySQL process was stopped, run it from this workspace in one PowerShell tab.

```powershell
& .\.local\mysql-8.4.13-winx64\bin\mysqld.exe --no-defaults "--datadir=$PWD/.local/mysql-data" --bind-address=127.0.0.1 --port=33416 --mysqlx=OFF --console
```

Run Streamlit in a second tab.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

## Submission gates

1. Manual Workbench GUI verification and two-session demonstration completed December 4. Restart MySQL and Streamlit if needed; rehearse with a fresh disposable schema on the defense laptop.
2. Use the [verified public URL](https://github.com/alibiten/SubTrack) at the top of the final report.
3. Four individual paragraphs are approved, as confirmed by the squad representative. Instructor acceptance of the privacy and internal-receipt scope remains unconfirmed.
4. The private final PDF has been assembled. Submit it through the course channel and attend the live defense; submission has not yet been confirmed.

