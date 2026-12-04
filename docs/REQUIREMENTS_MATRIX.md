# Lab 3 acceptance matrix

PASS indicates observed implementation or completed document work. FAIL records a reproduced gap within the stated check. NOT RUN applies to an unexecuted check or event. BLOCKED indicates an external prerequisite. No course grades are asserted. See [Phase 2 review](INDEPENDENT_REVIEW_READINESS.md), [Phase 3 test evidence](TEST_REPORT.md) and [rule-by-rule checks](BUSINESS_RULES.md).

| Lab 3 criterion | Points | Implementation | Evidence | Status | Remaining action |
| --- | ---: | --- | --- | --- | --- |
| Competitive differentiation and problem-solution fit | 10 combined | COMPETITIVE_ANALYSIS.md | Official vendor sources and traceable expected workflow benefits | PASS | Explain in defense |
| Lab 1 → Lab 2 → Final evolution | included above | CHANGELOG.md | All four instructor comments mapped to live schema and diagram | PASS | Include in PDF |
| Physical Crow's Foot ERD | 15 combined | erd/ physical relationships, attributes and constraints | INFORMATION_SCHEMA 11 tables, 49 columns, nine FKs, seven UNIQUE and 19 CHECK | PASS | Include SVG or readable panels in PDF |
| Mathematical 1NF, 2NF, 3NF, BCNF evaluation | included above | NORMALIZATION.md | Candidate-key closures and FD arguments for four tables, including normalized Notifications | PASS | Rehearse proofs |
| Steve Conger dynamic Views | included above | sql/01_schema_ddl.sql and app dashboard | Derived status, scheduling, aggregates, upcoming and unused live tests | PASS | Explain derived versus stored facts |
| Executable DDL and seed, 50–100+ rows | 15 | sql/01_schema_ddl.sql and 02_data_seed.sql | MySQL 8.4.13 native client and Connector/Python fresh execution, 326 rows | PASS | Run with Workbench as a presentation rehearsal |
| Workbench scripting verification | part of SQL and defense assessment | SQL scripts and concurrency_demo | Workbench 8.0.47 GRT parser and query module verified the prepared SQL and two-session lock on a separate MySQL instance | PASS | Cite [the Workbench transcript](evidence/phase5-workbench-scripting.txt) |
| Workbench GUI execution | part of SQL and defense assessment | SQL scripts and concurrency_demo | Installed Workbench opened. The interactive SQL Editor did not connect via automation and no GUI result was captured. | NOT RUN | Execute the [single-script procedure](WORKBENCH_VERIFICATION.md) and capture the GUI evidence |
| Exact SQL domains for imports | included in SQL constraints | Case-sensitive, NO PAD CHECKs | 15 valid literals accepted and 45 padded or lowercase variants rejected on MySQL | PASS | None |
| Canonical billing periods, actual payment dates and safe migration | included in application and SQL assessment | app/service.py, app/app.py, scripts/migrate_phase3.py | Month-end/leap-year cases, same-period race, legacy preservation and actual-date reporting | PASS | Preserve the private backup |
| Advanced analytics and locking | 10 | sql/03_business_queries.sql, concurrency_demo/, app/service.py | Eight analytical statements, Q09 and two-session result, application race and rollback | PASS | Rehearse both sessions |
| Independent LLM final audit | 10 combined | [External ChatGPT audit](SubTrack_Phase3_Independent_AI_Audit.md) and AI_AUDIT_PACKAGE.md | Static review passed. Reported DDL hash matches the frozen DDL. The reviewer examined existing runtime evidence. | PASS | Cite the audit and its scope in the PDF |
| Four independent reflections | included above | REFLECTION_QUESTIONS.md | Final audit and role-specific prompts are available | BLOCKED | Each member writes an original paragraph based on the supplied audit |
| Live MySQL interactive application | 15 combined | app/app.py and app/service.py | Browser screenshots and Streamlit widget integration evidence | PASS | Run on the defense laptop |
| CRUD and friendly MySQL errors | included above | app/app.py, database.py, service.py | Live create/update/archive and catalogue delete; MySQL 1062, 1451, 1452 | PASS | Show an eligible hard delete and one FK rejection |
| Dynamic dashboard charts and KPIs | included above | dashboard() and SQL Views | Live query outputs, widget KPI and captured UI | PASS | Demonstrate current data for a synthetic account |
| BR-01…15 exact implementation mappings | 10 combined | BUSINESS_RULES.md | Tests and precise enforcement boundaries | PASS | Include in PDF |
| Masking, data minimization and sequential numbering audit | included above | PRIVACY_AND_NUMBERING.md, app/service.py and DDL | Masked email, Argon2id, rollback and contiguous retained references | PASS | Present the demonstrated controls |
| Privacy and legal numbering scope | included above | PRIVACY_AND_NUMBERING.md | The app masks email and implements an internal reference ledger. It excludes TCKN and cards. | BLOCKED | Confirm rubric acceptance of data minimization, email masking and internal references |
| Joint five-minute walkthrough and individual Q&A | 15 | PRESENTATION_GUIDE.md | Timed guide and English/Turkish questions | NOT RUN | Rehearse together and attend the live defense |
| Active GitHub repository with setup documentation | deduction gate | [Public SubTrack repository](https://github.com/alibiten/SubTrack) and README.md | Anonymous API and clone confirmed public access, default branch and release file parity | PASS | Include the URL on PDF page 1 |
| Live UI connected to database | deduction gate | Streamlit and MySQL | Live UI and integration evidence | PASS | Keep the DB running for the defense |
| Resolve M:N explicitly | deduction gate | UserSubscriptions and physical ERD | Two mandatory FKs in live schema and derived flows | PASS | Explain duplicate enrollments |
| Single final PDF, GitHub link on first page, deadline | submission gate | REPORT_ASSEMBLY.md | Public URL, genuine audit and verified materials available | BLOCKED | Collect personal reflections and interactive Workbench evidence for the PDF |
