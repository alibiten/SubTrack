# Workbench two-session demo

1. Seed a disposable SubTrack schema, as described in the main README. The seed gives subscription 3, owned by user 3, a Pending payment keyed by the first day of the current UTC month. Run the demonstration in that month. Confirm that both Workbench sessions selected the same test schema. Use two independent connections and check that SELECT CONNECTION_ID() returns different values.
2. In Session A, run 01_session_a.sql without the commented COMMIT. It confirms the Pending payment with today's example actual date, updates the receipt counter and holds the subscription lock.
3. In Session B, run 02_session_b.sql. The SELECT FOR UPDATE waits while A holds the lock. Commit A promptly, before B's innodb_lock_wait_timeout expires.
4. B then reads the Paid row, reports duplicate, and rolls back. A's amount, currency and receipt are preserved. To rehearse rollback, seed a fresh test schema and run ROLLBACK in A in place of COMMIT. B then sees Pending. The application handles no-row insert and unauthorized cases as well.

Do this on a disposable schema. A completed run consumes its seed fixture. The same SQL was exercised with two independent connections in the evidence directory. The Workbench GUI remains a separate check.
