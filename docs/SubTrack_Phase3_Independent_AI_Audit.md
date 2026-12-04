# SubTrack — Independent Final AI Schema Audit

**Date:** 4 December 2026  
**Reviewer:** ChatGPT, separate from the local Codex implementation session  
**Scope:** Final Phase 3 review ZIP, complete `sql/01_schema_ddl.sql`, application source, ERD, documentation and recorded test evidence.  
**DDL SHA-256:** `4047782912acfd35042c0b820363343bcb49e6a0bcb5882b94f39558d4ec143c`

## Verification scope and decision

The archive contains 61 files, including the manifest; all 60 listed file hashes matched. The audit package embeds the final DDL (verified after normalizing text line endings). The DDL declares 11 base tables, seven views and seven triggers. The SVG ERD was rendered and visually inspected. The supplied evidence reports MySQL 8.4.13, 326 seed records, eight successful analytics queries, 11 successful MySQL integration cases and five successful Streamlit workflow groups. These runtime tests were not independently rerun by this reviewer.

**Decision: PASS for static technical review of the coursework implementation, conditional on the remaining submission and defense checks.** No additional critical implementation defect was established by this review. This is not a production security certification or a guaranteed course grade.

## Pros and cons

| Strength | Evidence and rationale |
|---|---|
| Reduced redundancy | Notifications no longer stores scheduled_at or the constant notification_type. v_reminder_schedule calculates the 24-hour offset. SubscriptionStatusHistory is the source of lifecycle status, with deterministic ordering by changed_at and history_id. |
| Relational structure | UserSubscriptions resolves Users–SubscriptionPlans M:N. UserProfiles uses a shared PK/FK. PaymentReceipts.payment_id is unique. The physical ERD labels the relationships and shows the optional dependent ends honestly. |
| Integrity | Named CHECK and UNIQUE constraints protect monetary domains, date ordering, exact status/cycle/role literals, receipt identity and reminder uniqueness. The Paid timestamp check and immutable payment/history triggers add protection. |
| Payment concurrency | app/service.py locks the owned subscription, canonicalizes the billing period, checks existing rows and locks ReceiptSequence before issuing a receipt. One transaction commits the payment, receipt and counter; the evidence includes a two-client race and rollback test. |
| Reporting and privacy | Views aggregate confirmed payments by currency and recorded actual payment date; projected spending is separate. Parameterized SQL, Argon2id, masked email and local loopback deployment are proportional coursework controls. |

| Weakness or boundary | Example and proportional response |
|---|---|
| Some invariants are application-level | Raw privileged SQL can insert a subscription without status history, insert a user without a profile, or insert Paid rows at different dates in the same logical billing period. The unique payment key rejects exact-date duplicates, not all logical-period duplicates. Keep setup access trusted and use the tested application workflow; document this distinction. |
| Receipt counter serializes confirmations | Different subscriptions still share the singleton sequence lock. This is intentional for contiguous committed internal receipt numbering. At higher scale, measure contention and retry deadlocks/timeouts; no redesign is necessary for the class demo. |
| Reminder and historical reporting limitations | In-app refresh only surfaces reminders during their due window; there is no background delivery. Renaming/reclassifying catalogue entries can affect report labels/grouping for historical payments. Legacy payment dates remain as originally recorded. Explain these limitations rather than claiming automatic notification delivery or a fully historical accounting system. |
| Privacy and legal scope | Email masking and internal receipt numbering do not establish legal invoice compliance. The app intentionally collects no TCKN/card details, and retention procedures remain proposed. Obtain instructor acceptance of the project-specific interpretation. |

## Three highest-priority follow-up actions

1. Execute the supplied Workbench procedure on the defense laptop and rehearse the real two-session locking demo. Native-client evidence is not a Workbench GUI verification.
2. Make the distinction between physical 1-to-0-or-1 cardinality and application-enforced exactly-one profile explicit in the oral defense. Likewise explain the logical payment-period and receipt issuance invariants as application transactions, not as universal DDL guarantees.
3. Complete the four genuine individual critiques, verify the published GitHub repository and setup instructions, obtain clarification on legal scope, and assemble the final PDF with the repository link at the top of page 1.

The audit does not assert that the instructor has accepted the legal interpretation, that the final report is submitted, or that the four team members have written their personal reflections. No new feature development is recommended before these gates unless a reproducible blocking problem is found.
