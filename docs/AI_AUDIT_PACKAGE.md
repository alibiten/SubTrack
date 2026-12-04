# Independent final schema audit package

SubTrack is Squad 16's local MySQL 8.4/InnoDB subscription tracker. It supports manual subscription and payment records, monthly/yearly plans, and multiple currencies. A user may explicitly track one plan twice. Cancelled history and actual payments are retained. The app submits parameterized SQL using the authenticated session ID. No client payment processor or automated reminder delivery exists.

## Prompt to give the independent reviewer

> Review the complete DDL below for a Database Systems I project. Give specific schema strengths and weaknesses. Identify the table, column, key, trigger, View or transaction boundary for every claim. Separate verified properties of the DDL from properties that depend on the application, service privileges or runtime testing. Check InnoDB/MySQL 8.4 syntax, candidate keys and FDs, null/uniqueness constraints, deletion policy, deterministic current status, cross-user access, negative prices and currencies, time handling, duplicate reminders, Paid timestamp integrity, retained payment history and receipt allocation. Audit the lock order and a two-client race, and point out bottlenecks that could matter at this project's scale. For any suspected defect, include an example of incorrect data or an interleaving and a test or proportional correction. Do not invent results or assume legal invoice compliance. Return a short pros/cons table followed by the three highest-priority findings.

## Application transaction contract

- Registration inserts account and shared-key profile in one transaction.
- Subscription creation locks the account row, checks existing plan enrollment, then inserts subscription, initial history and reminder atomically. Status transitions and reminder reconciliation lock the owned subscription first.
- Payment confirmation locks an owned subscription with SELECT FOR UPDATE. It derives a canonical UTC-date period from the original start day and Monthly or Yearly cycle, clamping an anniversary in a short month. It locks the entire half-open period range. A Paid row anywhere in that range blocks another confirmation, including a legacy noncanonical date. On success it writes the canonical key and user-entered actual payment date, then locks ReceiptSequence, inserts a receipt with its issuance time and increments the counter in the same transaction.
- The Phase 3 migration switches cycle/status/role checks to a case-sensitive NO PAD collation and removes the fixed reminder type. The one-type reminder key is now subscription and renewal. Migration leaves previous recorded payment dates, confirmed billing keys and receipt values unchanged.
- Dashboard queries filter by session user_id. In-app refresh records Sent when a reminder enters the current view within its due window. There is no row-level security in MySQL. Trusted setup SQL can bypass app-only rules.

## Independent response record

The supplied [independent ChatGPT audit](SubTrack_Phase3_Independent_AI_Audit.md) is dated December 4, 2026 and covers the Phase 3 archive, final DDL, app, ERD, documentation and recorded evidence. It returned **PASS for static technical review**, conditional on the remaining submission and defense checks. Its reported DDL SHA-256, `4047782912acfd35042c0b820363343bcb49e6a0bcb5882b94f39558d4ec143c`, matches the frozen SQL file. The reviewer assessed the supplied runtime evidence without independently rerunning the tests. [Local runtime evidence](TEST_REPORT.md)

The audit supports the existing schema and transaction design. Carry its scope boundaries into the report and defense, including the shared-key profile's SQL cardinality, application-enforced billing period and receipt rules, the shared counter lock, and reminder, historical reporting and legal limitations. The genuine response is retained verbatim. The four members' reflections remain pending.

## Complete MySQL DDL

```sql
-- Run once in a fresh project schema. No database or table is dropped.
CREATE DATABASE IF NOT EXISTS subtrack CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE subtrack;
SET time_zone = '+00:00';

CREATE TABLE Users (
    user_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    catalogue_role VARCHAR(16) COLLATE utf8mb4_0900_bin NOT NULL DEFAULT 'Subscriber',
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT ck_catalogue_role CHECK (catalogue_role IN ('Subscriber','Admin'))
) ENGINE=InnoDB;

CREATE TABLE UserProfiles (
    user_id BIGINT UNSIGNED PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    CONSTRAINT fk_profiles_user FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Categories (
    category_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(60) NOT NULL,
    CONSTRAINT uq_category_name UNIQUE (category_name)
) ENGINE=InnoDB;

CREATE TABLE Services (
    service_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    category_id BIGINT UNSIGNED NOT NULL,
    service_name VARCHAR(120) NOT NULL,
    website_url VARCHAR(255) NULL,
    CONSTRAINT uq_service_name UNIQUE (service_name),
    CONSTRAINT fk_services_category FOREIGN KEY (category_id) REFERENCES Categories(category_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE SubscriptionPlans (
    plan_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    service_id BIGINT UNSIGNED NOT NULL,
    plan_name VARCHAR(100) NOT NULL,
    standard_price DECIMAL(10,2) NOT NULL,
    currency CHAR(3) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    billing_cycle VARCHAR(10) COLLATE utf8mb4_0900_bin NOT NULL,
    CONSTRAINT uq_plan_identity UNIQUE (service_id,plan_name,billing_cycle),
    CONSTRAINT ck_plan_price CHECK (standard_price >= 0),
    CONSTRAINT ck_plan_currency CHECK (REGEXP_LIKE(currency,'^[A-Z]{3}$','c')),
    CONSTRAINT ck_billing_cycle CHECK (billing_cycle IN ('Monthly','Yearly')),
    CONSTRAINT fk_plans_service FOREIGN KEY (service_id) REFERENCES Services(service_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE UserSubscriptions (
    subscription_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    plan_id BIGINT UNSIGNED NOT NULL,
    start_at DATETIME(6) NOT NULL,
    next_renewal_at DATETIME(6) NOT NULL,
    agreed_price DECIMAL(10,2) NOT NULL,
    agreed_currency CHAR(3) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    marked_as_unused BOOLEAN NOT NULL DEFAULT FALSE,
    INDEX ix_subscription_owner_plan (user_id,plan_id),
    INDEX ix_subscription_renewal (next_renewal_at),
    CONSTRAINT ck_agreed_price CHECK (agreed_price >= 0),
    CONSTRAINT ck_agreed_currency CHECK (REGEXP_LIKE(agreed_currency,'^[A-Z]{3}$','c')),
    CONSTRAINT ck_renewal_after_start CHECK (next_renewal_at > start_at),
    CONSTRAINT ck_manual_unused CHECK (marked_as_unused IN (0,1)),
    CONSTRAINT fk_subscriptions_user FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE RESTRICT,
    CONSTRAINT fk_subscriptions_plan FOREIGN KEY (plan_id) REFERENCES SubscriptionPlans(plan_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE SubscriptionStatusHistory (
    history_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    subscription_id BIGINT UNSIGNED NOT NULL,
    new_status VARCHAR(12) COLLATE utf8mb4_0900_bin NOT NULL,
    changed_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    INDEX ix_history_latest (subscription_id,changed_at DESC,history_id DESC),
    CONSTRAINT ck_lifecycle_status CHECK (new_status IN ('Active','Paused','Cancelled','Expired')),
    CONSTRAINT fk_history_subscription FOREIGN KEY (subscription_id) REFERENCES UserSubscriptions(subscription_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE Payments (
    payment_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    subscription_id BIGINT UNSIGNED NOT NULL,
    billing_period_start DATE NOT NULL,
    paid_at DATETIME(6) NULL,
    amount DECIMAL(10,2) NOT NULL,
    currency CHAR(3) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    payment_status VARCHAR(10) COLLATE utf8mb4_0900_bin NOT NULL DEFAULT 'Pending',
    CONSTRAINT uq_payment_period UNIQUE (subscription_id,billing_period_start),
    INDEX ix_payment_reporting (payment_status,paid_at),
    CONSTRAINT ck_payment_amount CHECK (amount >= 0),
    CONSTRAINT ck_payment_currency CHECK (REGEXP_LIKE(currency,'^[A-Z]{3}$','c')),
    CONSTRAINT ck_payment_status CHECK (payment_status IN ('Pending','Paid','Failed')),
    CONSTRAINT ck_paid_timestamp CHECK (
        (payment_status = 'Paid' AND paid_at IS NOT NULL AND paid_at >= '1000-01-01')
        OR (payment_status <> 'Paid' AND paid_at IS NULL)
    ),
    CONSTRAINT fk_payments_subscription FOREIGN KEY (subscription_id) REFERENCES UserSubscriptions(subscription_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE Notifications (
    notification_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    subscription_id BIGINT UNSIGNED NOT NULL,
    renewal_at DATETIME(6) NOT NULL,
    sent_at DATETIME(6) NULL,
    status VARCHAR(12) COLLATE utf8mb4_0900_bin NOT NULL DEFAULT 'Pending',
    CONSTRAINT uq_reminder_identity UNIQUE (subscription_id,renewal_at),
    CONSTRAINT ck_reminder_status CHECK (status IN ('Pending','Sent','Failed','Cancelled')),
    CONSTRAINT ck_sent_timestamp CHECK ((status = 'Sent' AND sent_at IS NOT NULL) OR
                                        (status <> 'Sent' AND sent_at IS NULL)),
    CONSTRAINT fk_notifications_sub FOREIGN KEY (subscription_id) REFERENCES UserSubscriptions(subscription_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE ReceiptSequence (
    sequence_id TINYINT UNSIGNED PRIMARY KEY,
    next_number BIGINT UNSIGNED NOT NULL,
    CONSTRAINT ck_receipt_singleton CHECK (sequence_id = 1),
    CONSTRAINT ck_receipt_next CHECK (next_number > 0)
) ENGINE=InnoDB;

INSERT INTO ReceiptSequence (sequence_id,next_number) VALUES (1,1);

CREATE TABLE PaymentReceipts (
    receipt_number BIGINT UNSIGNED PRIMARY KEY,
    payment_id BIGINT UNSIGNED NOT NULL,
    issued_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    voided_at DATETIME(6) NULL,
    CONSTRAINT uq_receipt_payment UNIQUE (payment_id),
    CONSTRAINT ck_receipt_number CHECK (receipt_number > 0),
    CONSTRAINT ck_receipt_void_time CHECK (voided_at IS NULL OR voided_at >= issued_at),
    CONSTRAINT fk_receipts_payment FOREIGN KEY (payment_id) REFERENCES Payments(payment_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

DELIMITER //
CREATE TRIGGER bu_confirmed_payment BEFORE UPDATE ON Payments FOR EACH ROW
BEGIN
    IF OLD.payment_status = 'Paid' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Confirmed payments are immutable';
    END IF;
END//
CREATE TRIGGER bd_confirmed_payment BEFORE DELETE ON Payments FOR EACH ROW
BEGIN
    IF OLD.payment_status = 'Paid' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Confirmed payments are retained';
    END IF;
END//
CREATE TRIGGER bu_status_history BEFORE UPDATE ON SubscriptionStatusHistory FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Subscription status history is append-only';
END//
CREATE TRIGGER bd_status_history BEFORE DELETE ON SubscriptionStatusHistory FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Subscription status history is retained';
END//
CREATE TRIGGER bi_payment_receipt BEFORE INSERT ON PaymentReceipts FOR EACH ROW
BEGIN
    IF NOT EXISTS (SELECT 1 FROM Payments WHERE payment_id=NEW.payment_id AND payment_status='Paid') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A receipt requires a confirmed payment';
    END IF;
END//
CREATE TRIGGER bu_receipt BEFORE UPDATE ON PaymentReceipts FOR EACH ROW
BEGIN
    IF NEW.receipt_number <> OLD.receipt_number OR NEW.payment_id <> OLD.payment_id
       OR NEW.issued_at <> OLD.issued_at OR OLD.voided_at IS NOT NULL OR NEW.voided_at IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A receipt can only be marked void once';
    END IF;
END//
CREATE TRIGGER bd_receipt BEFORE DELETE ON PaymentReceipts FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Keep the receipt number and mark it void';
END//
DELIMITER ;

CREATE SQL SECURITY INVOKER VIEW v_current_subscription_status AS
SELECT subscription_id, new_status AS current_status, changed_at, history_id
FROM (
    SELECT subscription_id, new_status, changed_at, history_id,
           ROW_NUMBER() OVER (PARTITION BY subscription_id ORDER BY changed_at DESC,history_id DESC) AS row_num
    FROM SubscriptionStatusHistory
) AS ranked
WHERE row_num=1;

CREATE SQL SECURITY INVOKER VIEW v_subscription_details AS
SELECT us.*, cs.current_status, cs.changed_at AS status_changed_at,
       p.plan_name,p.billing_cycle,s.service_name,c.category_id,c.category_name
FROM UserSubscriptions us
JOIN v_current_subscription_status cs USING (subscription_id)
JOIN SubscriptionPlans p USING (plan_id)
JOIN Services s USING (service_id)
JOIN Categories c USING (category_id);

CREATE SQL SECURITY INVOKER VIEW v_reminder_schedule AS
SELECT n.notification_id,n.subscription_id,d.user_id,d.service_name,d.plan_name,
       n.renewal_at,n.renewal_at - INTERVAL 24 HOUR AS scheduled_at,n.sent_at,
       n.status,d.marked_as_unused,
       (d.current_status='Active' AND n.renewal_at=d.next_renewal_at AND
        UTC_TIMESTAMP(6) >= n.renewal_at - INTERVAL 24 HOUR AND
        UTC_TIMESTAMP(6) < n.renewal_at) AS in_due_window
FROM Notifications n JOIN v_subscription_details d USING (subscription_id);

CREATE SQL SECURITY INVOKER VIEW v_monthly_confirmed_spending AS
SELECT us.user_id,EXTRACT(YEAR_MONTH FROM p.paid_at) AS spending_month,p.currency,
       SUM(p.amount) AS confirmed_total,COUNT(*) AS payment_count
FROM Payments p JOIN UserSubscriptions us USING (subscription_id)
WHERE p.payment_status='Paid'
GROUP BY us.user_id,EXTRACT(YEAR_MONTH FROM p.paid_at),p.currency;

CREATE SQL SECURITY INVOKER VIEW v_category_confirmed_spending AS
SELECT d.user_id,d.category_id,d.category_name,YEAR(p.paid_at) AS spending_year,p.currency,
       SUM(p.amount) AS confirmed_total,COUNT(*) AS payment_count
FROM Payments p JOIN v_subscription_details d USING (subscription_id)
WHERE p.payment_status='Paid'
GROUP BY d.user_id,d.category_id,d.category_name,YEAR(p.paid_at),p.currency;

CREATE SQL SECURITY INVOKER VIEW v_upcoming_renewals AS
SELECT subscription_id,user_id,service_name,plan_name,billing_cycle,
       next_renewal_at,agreed_price AS projected_amount,agreed_currency AS currency
FROM v_subscription_details
WHERE current_status='Active' AND next_renewal_at >= UTC_TIMESTAMP(6);

CREATE SQL SECURITY INVOKER VIEW v_active_unused_subscriptions AS
SELECT subscription_id,user_id,service_name,plan_name,billing_cycle,
       next_renewal_at,agreed_price,agreed_currency
FROM v_subscription_details
WHERE current_status='Active' AND marked_as_unused=TRUE;
```
