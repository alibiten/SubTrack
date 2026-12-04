-- Use the same disposable schema, on a separate MySQL connection.
SET time_zone = '+00:00';
START TRANSACTION;
SELECT subscription_id FROM UserSubscriptions
WHERE subscription_id=3 AND user_id=3 FOR UPDATE;
-- This runs after Session A releases the lock.
SELECT p.payment_id,p.payment_status,p.amount,p.currency,r.receipt_number,
       IF(p.payment_status='Paid','duplicate','still pending') AS result
FROM Payments p LEFT JOIN PaymentReceipts r USING (payment_id)
WHERE p.subscription_id=3
  AND p.billing_period_start=CAST(DATE_FORMAT(UTC_DATE(),'%Y-%m-01') AS DATE) FOR UPDATE;
ROLLBACK;
