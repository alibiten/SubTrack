# Business-rule traceability

BR-01 through BR-15 follow the Lab 1 deterministic rules, with Lab 2 mappings and final instructor feedback applied. Evidence names refer to tests/mysql_integration.py and recorded results in evidence/.

| Rule | Requirement and exact enforcement | Evidence |
| --- | --- | --- |
| BR-01 | Unique account email through Users.uq_users_email, case-insensitive collation, and login/registration normalization. | registration_profile_and_login |
| BR-02 | Each service has one category and each plan one service. NOT NULL and Services.fk_services_category / SubscriptionPlans.fk_plans_service. | constraints_and_catalogue_crud |
| BR-03 | UserSubscriptions.fk_subscriptions_user and fk_subscriptions_plan enforce an owner/plan. add_subscription locks Users before checking duplicates and requires explicit UI confirmation. | duplicate_subscription_and_initial_history_rollback; browser evidence |
| BR-04 | ck_plan_price, ck_agreed_price and ck_payment_amount enforce nonnegative values. terms validates monetary form input and two decimal places. | constraints_and_catalogue_crud |
| BR-05 | ck_billing_cycle restricts plans and ck_lifecycle_status restricts history to Active, Paused, Cancelled or Expired. Case-sensitive, NO PAD comparisons reject padded and differently capitalized values. | exact_sql_domains_and_single_type_reminders |
| BR-06 | ck_renewal_after_start enforces next_renewal_at > start_at; form and service provide friendly feedback. | constraints_and_catalogue_crud |
| BR-07 | Payments.uq_payment_period covers subscription_id and billing_period_start. Under the owned parent lock, confirm_payment maps the selected date to its original-start billing period, searches the full range for a Paid row including legacy keys, and stores the canonical start for new confirmations. | concurrent_payment_confirmation; canonical_periods_actual_date_and_legacy_keys |
| BR-08 | add_subscription writes initial Active history atomically. update_subscription appends status and reconciles reminders in one transaction under the ownership lock. History is append-only. | duplicate_subscription_and_initial_history_rollback; status_rollback_and_ownership; status_ties_unused_due_reminders_and_cancel |
| BR-09 | Cancellation appends Cancelled, archives in UI and preserves Payments and status rows through RESTRICT and retention triggers. | status_ties_unused_due_reminders_and_cancel |
| BR-10 | v_reminder_schedule derives renewal_at − 24 hours. refresh_reminders marks eligible rows Sent when surfaced in app. An active unused flag adds a review warning. | status_ties_unused_due_reminders_and_cancel |
| BR-11 | UserSubscriptions.marked_as_unused is a manual usage flag. Status derives only from history. | status_ties_unused_due_reminders_and_cancel |
| BR-12 | Notifications.uq_reminder_identity covers subscription and renewal. Renewal is the only reminder type, so the two-column key gives the previous rule the same practical effect. sync_reminder cancels pending rows for inactive or rescheduled subscriptions. Sent history is kept. | exact_sql_domains_and_single_type_reminders; status_ties_unused_due_reminders_and_cancel |
| BR-13 | Streamlit session selects actor, all private reads filter owner, and mutations lock the owned subscription. No MySQL row-level policy is assumed. | status_rollback_and_ownership |
| BR-14 | Paid-only spending Views sum historical Payments.amount separately by currency and group by the recorded payment date. New confirmations store the user-entered actual date. Existing dates stay as recorded. The annual dashboard rolls up monthly values and category reports join the catalogue. Paid rows are immutable and report labels follow current catalogue names. | canonical_periods_actual_date_and_legacy_keys; reconnect_and_confirmed_dashboard_views; SQL query evidence |
| BR-15 | UI requires a payment acknowledgment. confirm_payment validates actual payment date from subscription start through today in UTC. ck_paid_timestamp requires paid_at for Paid. Receipts record their own issuance time. Pending remains excluded. | exact_sql_domains_and_single_type_reminders; canonical_periods_actual_date_and_legacy_keys; receipt_and_confirmation_rollback |
| BR-16 | UserProfiles.user_id shared PK/FK allows zero or one profile. register creates exactly one in the account transaction. | registration_profile_and_login; registration_rolls_back_when_profile_insert_fails |
| BR-17 | Issuance locks ReceiptSequence, inserts PaymentReceipts, increments counter and confirms payment atomically. Paid/receipt triggers retain committed history. | receipt_and_confirmation_rollback; concurrent_payment_confirmation |
| BR-18 | Users.catalogue_role and require_catalogue_access scope catalogue CRUD. Foreign keys protect in-use records. | constraints_and_catalogue_crud; browser evidence |

Direct setup/seed SQL is trusted and bypasses account-gated workflows. Only the app transaction guarantees a history row for a new subscription, serializes duplicates, and creates a receipt for a confirmed payment with a gapless reference.
