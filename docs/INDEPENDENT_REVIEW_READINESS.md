# Phase 2 independent review readiness

This is the Phase 2 snapshot. The team subsequently reported an independent review of the archive. The corrected behavior and fresh results are in the [Phase 3 test report](TEST_REPORT.md). The padded-value issue, period identity, receipt/date semantics and constant reminder column were addressed in Phase 3.

Rechecked on December 4, 2026, Europe/Istanbul. The application and DDL were held at the Phase 1 implementation. This is an internal pre-review with live test evidence. The independent review response and the four individual reflections are pending.

## Lab 3 and Lab 2

The evaluation uses the official Lab 3 specification, pp. 1–2, and the Lab 2 ERD and business-rule mapping, pp. 2–3 and 5–7. See the [acceptance matrix](REQUIREMENTS_MATRIX.md) for the eight graded dimensions, deduction triggers and submission gates. The test results are in the [test report](TEST_REPORT.md).

| Lab 2 feedback | Live verification |
| --- | --- |
| `Notifications.scheduled_at` is calculated | The base column is absent. `v_reminder_schedule` derives renewal minus 24 hours. The fresh suite checked the exact offset and in-window behavior. |
| `SubscriptionStatusHistory.old_status` and `UserSubscriptions.status` repeat history | Both columns are absent. Initial and later states live in history. The current-status View orders by timestamp and history ID, and the fresh suite verified the timestamp-tie case and atomic writes. |
| Purpose of `is_unused` unclear | The old field is absent. `marked_as_unused` is a manual usage flag. The suite verified that an active subscription stays active and appears in the unused View and reminder path. |
| No 1:1 relationship | `UserProfiles.user_id` is both PK and non-null FK to Users. SQL permits zero or one profile per user and exactly one parent per profile. Registration gives one profile per user in the application transaction. The live suite verified uniqueness, account/profile rollback and cascade for a pristine user. |
| Relationship lines lack verb labels | The Draw.io has nine labelled FK edges, each represented in the SVG. The verifier derived parent and child cardinality from FK nullability and child-side unique keys and compared it with the Draw.io. |

## Why 8 became 11

The eight Lab 2 base entities remain. Each added table has one narrow responsibility.

| Added base table | Justification and boundary |
| --- | --- |
| `UserProfiles` | Stores the editable display name outside the login and role fields. The shared PK/FK models the instructor's required 1:1 relationship without another ID. This is an entity/lifecycle decision. The prior name column could coexist with email in a normalized Users relation. |
| `PaymentReceipts` | Stores one internal issued reference per confirmed payment in the app workflow. The ledger owns its immutable number, issue time and optional void time. A unique FK to Payments supplies the optional 1:1 from the payment side. Retained voids preserve the committed sequence. It introduces no payment instrument data. |
| `ReceiptSequence` | Stores one transactionally locked row containing the next number. Issuance can serialize even when the receipt ledger is empty, and a rollback restores payment, receipt and counter together. This is coordination state under the issuer transaction, with no FK to receipts. |

The expansion adds two relationship edges to the seven original FKs. It leaves the Users-to-Plans many-to-many resolved through UserSubscriptions. The singleton is an integrity control for the internal numbering workflow. It limits concurrent receipt issuance throughput by design. The [changelog](CHANGELOG.md) and [numbering proof](PRIVACY_AND_NUMBERING.md) record the rationale and guarantee.

## Live ERD check

Regenerating both formats from live `INFORMATION_SCHEMA` produced byte-identical files. They show 11 base tables, 50 base columns, nine foreign keys, seven non-PK UNIQUE constraints and 19 enforced CHECK constraints. A separate structural comparison reproduced the packaged DDL on a fresh schema and matched columns, keys, checks, indexes, FK actions, Views and triggers against the live schema. Secondary indexes, triggers and View definitions are verified by metadata and supplied in SQL. The ERD shows the base tables and their relational constraints. [Metadata and integrity probe output](evidence/phase2-physical-review.txt)

## Findings for the independent reviewer

| Finding | Evidence and impact |
| --- | --- |
| Padded cycle and state values can pass direct SQL checks | Verified with rolled-back writes on MySQL 8.4.13. `utf8mb4_bin` accepts trailing-space equivalents in CHECK comparisons. The test stored `Monthly ` and read `Active ` from the current-status View. Normal UI selectors send canonical text. An imported padded lifecycle value can conflict with exact Python comparisons, such as the edit form's state index. This is a concrete integrity defect at the SQL/import boundary. Evaluate exact-value checks with a no-padding collation or equivalent validation after review. |
| Authorization and gapless issuance rely on the trusted application | A single local MySQL app account has schema-wide DML. Owner-scoped queries and role gates passed the workflow checks, and parameterized queries keep normal UI inputs separate from SQL. Direct SQL credentials confer broader powers, including writing records outside the profile or receipt-producing workflows. The sequence check restricts its key to 1, while presence of that row depends on initialization and controlled DML. The localhost deployment has no application login throttling. Keep the evidence scoped to the local course setup. |
| Billing-period identity is entered manually | The database guarantees one payment per exact subscription/date pair. The service permits an owner-entered past date on or after subscription start and does not infer a canonical Monthly or Yearly period. Two distinct keys can describe the same real-world interval if entered incorrectly. Confirmed spending is booked by the UTC app confirmation timestamp, so late entry can shift the reporting month. |
| The fixed notification type is a normalization exception | With one logical type, the CHECK fixes `notification_type` under SQL comparison semantics. The reminder's minimal natural key is subscription and renewal, despite the wider declared UNIQUE. The constant-value dependency is recorded in the [normalization proofs](NORMALIZATION.md). SubscriptionPlans, Payments and UserSubscriptions satisfy the three-table proof requirement under their stated dependencies. |
| In-app reminders depend on opening the dashboard within the due window | Renewal dates and reminder times are tracked, and missed windows can leave an old reminder Pending until a relevant subscription edit. The product has no background delivery, automatic renewal advancement or provider-side cancellation. |
| Lab 3 rubric interpretation remains open | The local app masks account email and excludes TCKN and card data. The internal reference ledger demonstrates rollback-safe numbering and retained voids. Get instructor acceptance for this privacy and numbering scope. The competitor comparison supports qualitative workflow value. Measured ROI was outside the project validation. |

The Workbench GUI run, independent LLM audit, four personal reflections, GitHub publication, final PDF and live defense remain open. [Workbench procedure](WORKBENCH_VERIFICATION.md) · [Independent audit package](AI_AUDIT_PACKAGE.md) · [Report assembly](REPORT_ASSEMBLY.md)
