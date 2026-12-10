# Test report

## December 4 manual Workbench GUI verification

The supplied manual verification record shows Workbench 26.10.0.1 connecting to MySQL 8.4.13 on December 4. The fresh verification script returned 11 tables, seven views, eight users, eight profiles, 24 subscriptions, 99 payments and 96 receipts. Visible Output entries were OK; the complete intermediate output was not captured. Independent GUI sessions 1777 and 1782 demonstrated payment 130, receipt 97 and the second session's Paid/duplicate result. The GUI wait duration was not measured; recorded separate two-connection tests establish the lock wait. Screenshots are in the private course report.

The earlier sections below are historical test records; NOT RUN describes their earlier phase status, not the current GUI status. No new runtime tests were performed during the final report edits.

## Phase 5 Workbench and publication

| Check | Status | Evidence |
| --- | --- | --- |
| Workbench installation | PASS | Oracle-signed Workbench 8.0.47 MSI installed with Windows Installer exit code 0. The installed app launched. |
| Workbench scripting | PASS | Real Workbench GRT parser and query module ran the prepared DDL, seed, eight analytics, two locking reads and summary against a separate loopback instance. Workbench sessions 13 and 14 reproduced the wait and duplicate response. |
| Interactive Workbench GUI | NOT RUN | The Windows Computer Use pipe was unavailable. The launched interactive SQL Editor did not connect through automation, so no GUI screenshot was captured. |
| Native MySQL and data preservation | PASS | A separate disposable schema passed the same native SQL and two-connection lock check. All 99 live payments, 96 receipts and the counter matched before and after. |
| Public GitHub | PASS | Anonymous API request and clean clone verified public access and expected files. The published history uses the authenticated GitHub noreply identity. |

[Workbench transcript](evidence/phase5-workbench-scripting.txt) · [Native lock evidence](evidence/phase5-native-lock.txt) · [Full native SQL results](evidence/phase5-native-workbench-script.txt) · [Public repository evidence](evidence/phase5-publication.txt)

## Phase 3 release checks

The final schema and app were checked on MySQL 8.4.13 and Streamlit 1.68.0. The prior padded-value failure is closed. The Phase 1 and Phase 2 evidence below remains historical.

| Check | Status | Observed result |
| --- | --- | --- |
| Fresh setup, seed and SQL analytics | PASS | 326 rows in 11 base tables, all eight analytics and both Q09 locking reads. Result rows were 64, 16, 64, 21, 64, 4, 20, 12, 1 and 1. |
| Canonical database domains | PASS | 15 valid literals accepted and 45 leading-space, trailing-space and lowercase variants rejected across catalogue role, cycle, lifecycle, payment and reminder status. Fixed numeric domains and single-type reminder uniqueness passed. |
| Canonical periods and actual expenditure date | PASS | Two app requests with distinct dates in one clamped month produced confirmed/duplicate. Checked leap-year yearly boundaries, preservation of a legacy Paid date, canonicalization of a legacy Pending row, invalid actual dates, actual-date monthly/year/category grouping and separate receipt issuance time. |
| Ownership, payment replay, receipts and rollback | PASS | Full 11-case MySQL suite passed. The existing two-client race, unauthorized payment, receipt rollback, status rollback, profile and CRUD tests passed. |
| Streamlit workflows | PASS | All five workflow groups passed. The widget test entered an actual payment date, observed the duplicate warning on another date in the period and checked the dashboard after a new session. |
| Migration and preservation | PASS | Restored the private backup on a disposable schema, rejected padded data before DDL, migrated, and repeated safely. Migrated the backed-up live schema while Streamlit was stopped. Comparison confirmed all 99 payments and 96 receipts unchanged, along with counter, status history and retained reminder fields. |
| Physical ERD and metadata | PASS | Regenerated SVG and Draw.io from actual metadata. The migrated and fresh schemas matched, including 49 base columns, nine FKs and 19 enforced CHECKs. |
| Native two-session example | PASS | B waited on A's subscription lock and reported duplicate after A committed. The Workbench-generated verification script also passed through the native MySQL client. |
| Workbench GUI | NOT RUN | No Workbench installation in this workspace. [GUI verification procedure](WORKBENCH_VERIFICATION.md) |
| Independent static audit of the corrected DDL | PASS | Phase 4 retained the [genuine ChatGPT audit](SubTrack_Phase3_Independent_AI_Audit.md). The reviewer evaluated existing runtime evidence. |
| Personal reflections, GitHub, final PDF | BLOCKED | Requires original paragraphs, publication authorization and report inputs. |

[Database suite](evidence/phase3-mysql-integration.txt) · [Streamlit suite](evidence/phase3-streamlit-integration.txt) · [Query grids](evidence/phase3-seed-query-results.txt) · [Migration rehearsal](evidence/phase3-migration-rehearsal.txt) · [Live migration](evidence/phase3-live-migration.txt) · [Physical verification](evidence/phase3-physical-review.txt) · [Two-session run](evidence/phase3-two-session-demo.txt)

## Phase 2 fresh recheck

MySQL 8.4.13 returned 326 seed rows and nine passing DB cases in a fresh disposable schema. All five Streamlit workflow groups passed against that schema. The exact generated Workbench script also passed in the official MySQL client on a different fresh schema. Workbench GUI remains **NOT RUN**. Live metadata matched that second schema and both ERD formats regenerated byte-for-byte. The rollback probes found one **FAIL** at the exact-value import boundary, where padded cycle/status values pass the current SQL comparisons. [Database rerun](evidence/phase2-mysql-integration.txt) · [UI rerun](evidence/phase2-streamlit-integration.txt) · [Full seed/query results](evidence/phase2-seed-query-results.txt) · [Phase 2 metadata and probes](evidence/phase2-physical-review.txt)

## Phase 1 baseline

Run on Windows 10 build 19045 on December 4, 2026 using Python 3.12.14, Streamlit 1.68.0, Connector/Python 9.7.0 and MySQL Community Server 8.4.13. The server used a project-local data directory and loopback port 33416. The app used a separate schema-scoped SQL account. Integration checks ran against disposable schema subtrack_test_b319ac02cf.

| Check | Status | Observed result |
| --- | --- | --- |
| Fresh DDL and seed | PASS | MySQL native client executed both scripts. Connector/Python reproduced setup in a fresh schema, with 326 rows across 11 tables. |
| Advanced analytics | PASS | Eight nonempty analytical queries plus two Q09 locking result sets. Full results are preserved. |
| Foreign keys, uniqueness and CHECK | PASS | 1062 duplicate email/payment/reminder/profile; 1451 on referenced parent; 1452 on missing FK; 3819 on invalid values including missing Paid timestamp. |
| Registration/login/profile | PASS | Valid login, failed login, normalized duplicate email, unauthorized login input treated as data, masked email, shared-key uniqueness and cascade for a user without subscriptions. Injected profile insert failure rolled back the user. |
| Live subscription CRUD | PASS | Widget-based create, confirmed duplicate, unused flag, explicit payment, cancellation and retained payment. |
| Catalogue CRUD and errors | PASS | Subscriber add, operator maintenance gate, price update, blocked FK delete and eligible hard delete. Streamlit also displayed the actual FK rejection. |
| Ownership | PASS | User 2 was denied read/write on user 1's subscription, and the Pending row was retained. |
| Concurrent payment confirmation | PASS | Two app requests blocked behind a deliberately held subscription row. The 23 EUR request confirmed receipt 98 and the 19 EUR request returned duplicate. Confirmed amount/currency remained 23 EUR. |
| Payment and number rollback | PASS | A trigger interrupted counter update after receipt insertion. Payment and receipt insertion rolled back and the counter stayed unchanged. Retry issued that number, and voiding preserved sequence continuity. |
| Status integrity | PASS | Equal changed_at selected the largest history_id. Initial create and status update rollback tests rejected injected faults without partial state. |
| Dynamic reminders | PASS | Exactly 24 hours derived from renewal_at. Due in-app presentation, duplicate rejection, cancellation of pending reminders and retention of Sent history observed. |
| Dashboard and persistent reads | PASS | Actual queries and live browser rendering. Widget suite confirmed a 6.25 EUR KPI after a new application session. |
| Streamlit process restart | PASS | A synthetic profile change and confirmed spending remained visible after the first process exited, a second process started and a new browser session signed in. |
| Physical ERD | PASS | Generated from live metadata. Validated table/column count, all FK routes and delete policies, and constraint inventory. |
| Workbench GUI | NOT RUN | Workbench was not installed. The two-session scripts were executed using two real MySQL connections and the official MySQL client ran the main scripts. |
| Independent audit and member reflections | BLOCKED | Requires actual external review and personal writing. |

The nine database integration cases are recorded in [mysql-integration.txt](evidence/mysql-integration.txt). The Streamlit widget checks are in [streamlit-integration.txt](evidence/streamlit-integration.txt). See the [browser restart log](evidence/browser.txt), [dashboard](evidence/dashboard.png), [payment screen](evidence/payments.png), [analytics output](evidence/seed-query-results.txt), [metadata validation](evidence/erd-metadata.txt) and [two-session SQL result](evidence/two-session-demo.txt).

Reproduce from the repository root with the local SQL administrator's ignored client option file. The database suite prints the disposable schema name. Substitute it for the Streamlit widget run.

```powershell
.\.venv\Scripts\python.exe tests/mysql_integration.py --admin-config .local/root.env
.\.venv\Scripts\python.exe tests/streamlit_integration.py --admin-config .local/root.env --schema subtrack_test_<suffix>
```
