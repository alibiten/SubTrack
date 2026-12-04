# Schema evolution

Lab 1 began with seven entities and added Notifications for the 24-hour renewal warning. It established BR-01 through BR-15, separated catalogue, agreed and paid prices, and kept payment and status history. Lab 2 drew the eight-table PostgreSQL proposal with mandatory parent FKs, the Users-to-Plans junction and restricted historical deletion. Lab 2 specified example transactions and mock flows for later implementation.

| Final change | Reason |
| --- | --- |
| InnoDB, utf8mb4, BIGINT UNSIGNED AUTO_INCREMENT, DATETIME(6) UTC and explicit keys | The final specification requires MySQL. The API uses parameterized MySQL statements and application ownership checks. |
| Remove Notifications.scheduled_at | The schedule always equals renewal_at minus 24 hours. The view calculates it, fulfilling the instructor's Conger feedback. |
| Remove UserSubscriptions.status and SubscriptionStatusHistory.old_status | History holds the initial and every subsequent status. Latest changed_at, then highest history_id, gives a deterministic current row. A transaction inserts the subscription, initial status and first reminder. |
| Rename is_unused to marked_as_unused | Indicates a manual usage assessment and can coexist with any lifecycle status. |
| Add UserProfiles with shared PK/FK | Editable display name lives separately from authentication/authorization. DB allows zero or one profile per user; atomic registration creates exactly one. |
| Label all relationships and retain UserSubscriptions junction | Makes ownership, billing and classification relationships explicit. Duplicate plans remain possible with confirmation. |
| Enforce paid timestamp and preserve confirmed rows | Paid requires paid_at; confirmation locks the owned subscription and preserves amount, currency and confirmed history. |
| Add minimal receipt ledger and singleton counter | Allocates internal reference numbers transactionally and retains receipts marked void. |
| Add Users.catalogue_role | Authenticated users can add missing catalogue entries. Administrators maintain or delete eligible rows. |
The eight Lab 2 entities were retained. `UserProfiles` models the shared-key profile requirement. `PaymentReceipts` records issued internal numbers and retained voids, while `ReceiptSequence` supplies a stable row to lock during issuance, including before the first receipt exists. Phase 2 verified the 8-to-11 transition against the actual schema. [Verification and design boundaries](INDEPENDENT_REVIEW_READINESS.md)

## Phase 3 targeted corrections

- Use case-sensitive, NO PAD comparisons for the permitted cycle, lifecycle, payment, reminder and catalogue-role values. Store catalogue roles as checked text because ENUM input can normalize variants before a CHECK runs.
- Anchor monthly and yearly billing periods to the original UTC start date. Clamp the anchor day in short months and non-leap years, then return to the original day when possible. Look for any existing Paid row in the entire period under the owned subscription row lock, including older rows keyed by a noncanonical date.
- Remove the constant reminder type. Single-type reminders now have one row per subscription and renewal date.
- Collect the actual payment date separately from the selected billing period and the receipt's issuance timestamp. Existing payment dates and receipt data remain as recorded. The migration changes structure and checks without rekeying confirmed payments.

