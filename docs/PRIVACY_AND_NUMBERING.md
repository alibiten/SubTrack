# Privacy and internal receipt numbering

## Implemented privacy controls

SubTrack stores account email, display name, salted Argon2id password hashes and personal subscription and payment records. The profile masks the email (for example, `a***@e***`). Password hashes are used during sign-in and never displayed. The app scopes financial access to the authenticated owner, including for catalogue administrators. The documented setup binds the app and database to loopback. The project collects no national identity numbers, card numbers, bank identifiers or banking credentials. The public screenshots use fictional data.

## Retention and deletion limits

The local demo has no automated data-subject request workflow or production retention and backup controls. Deleting a user with no subscriptions can cascade to the profile. Existing subscriber history is protected by restrictive foreign keys and append-only safeguards. A deployment would need an operator-led process to verify requests, review retention obligations, handle retained records and backups, and document disposal. Records that can still be linked to a person require protection. [KVKK law](https://www.kvkk.gov.tr/Icerik/6649/Personal-Data-Protection-Law), [KVKK erasure by-law](https://www.kvkk.gov.tr/Icerik/6636/By-Law-on-Erasure-Destruction-or-Anonymization-of-Personal-Data) and [GDPR Articles 5 and 17](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/)

## Internal receipt guarantee

In one InnoDB transaction, the app locks the owned subscription, confirms the payment, locks the singleton receipt sequence with `SELECT FOR UPDATE`, inserts the receipt and advances the counter. The unique payment foreign key prevents a second receipt for the same payment. Rollback leaves the payment, receipt and counter unchanged. Voiding retains the number, preserves the expenditure and keeps the billing period occupied.

Starting from a contiguous sequence, each successful issuance appends the next number. Failed or duplicate confirmations leave the committed sequence unchanged. The seed initializes 96 contiguous receipts and the next number in one transaction. The integration test verifies that a failure after receipt insertion rolls back and that retry uses the same available number. The guarantee applies to the app's issuance transaction with controlled administrative access. Privileged direct writes can bypass it, and internal `AUTO_INCREMENT` IDs can have gaps. [Test report](TEST_REPORT.md)

The receipts are internal payment-confirmation references. Legal invoices and tax reporting fall outside the project scope. Instructor acceptance of email masking and internal numbering for the rubric remains unconfirmed.
