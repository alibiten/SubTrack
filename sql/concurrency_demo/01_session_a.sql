-- Use a fresh, SEEDED disposable schema on this connection.
-- Set it with Workbench's default schema or USE subtrack_test_<suffix>.
SET time_zone = '+00:00';
SET @sid=3, @owner=3, @period=CAST(DATE_FORMAT(UTC_DATE(),'%Y-%m-01') AS DATE),
    @owned=NULL, @payment=NULL, @number=NULL;
START TRANSACTION;
SELECT subscription_id INTO @owned
FROM UserSubscriptions WHERE subscription_id=@sid AND user_id=@owner FOR UPDATE;
SELECT payment_id INTO @payment FROM Payments
WHERE subscription_id=@sid AND billing_period_start=@period
  AND payment_status='Pending' AND @owned=@sid FOR UPDATE;
UPDATE Payments SET payment_status='Paid',paid_at=UTC_DATE(),amount=3.25,currency='USD'
WHERE payment_id=@payment AND payment_status='Pending';
SELECT next_number INTO @number FROM ReceiptSequence WHERE sequence_id=1 AND @payment IS NOT NULL FOR UPDATE;
INSERT INTO PaymentReceipts (receipt_number,payment_id)
SELECT @number,@payment WHERE @number IS NOT NULL;
UPDATE ReceiptSequence SET next_number=next_number+1 WHERE sequence_id=1 AND next_number=@number;
SELECT @payment AS confirmed_payment_id,@number AS assigned_receipt;
-- Leave this transaction open. Start Session B, then execute COMMIT here.
-- COMMIT;
