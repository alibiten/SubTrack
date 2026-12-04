# SubTrack workspace instructions

Build the Database Systems I SubTrack project against MySQL 8.4 and Python 3.12. Use the Lab 3 specification over superseded Lab 1/2 choices. Preserve BR-01 through BR-15 and document enforcement boundaries.

- Work within SubTrack. Keep private references, personal data, local runtimes and credentials out of Git. Do not publish externally without explicit authorization.
- Use parameterized SQL, InnoDB transactions and UTC. Scope subscriber operations to the authenticated user. Preserve payment, receipt and status history.
- Use simple Python functions and explicit SQL. Record substantial schema changes in the changelog before implementation.
- Run integration checks against a fresh disposable SubTrack schema, never an existing application database. Document actual results and commands in docs/TEST_REPORT.md.
- Update docs/PROJECT_STATUS.md when handing off incomplete work.
