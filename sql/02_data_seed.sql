-- Fresh schema only. Synthetic accounts have disabled password hashes.
USE subtrack;
SET time_zone = '+00:00';
SET @month_start = CAST(DATE_FORMAT(UTC_DATE(),'%Y-%m-01') AS DATE);
SET @seed_time = UTC_TIMESTAMP(6);

START TRANSACTION;
INSERT INTO Users (user_id,email,password_hash) VALUES
(1,'avery@example.test','disabled'),(2,'mika@example.test','disabled'),
(3,'riley@example.test','disabled'),(4,'taylor@example.test','disabled'),
(5,'jordan@example.test','disabled'),(6,'river@example.test','disabled'),
(7,'blair@example.test','disabled'),(8,'casey@example.test','disabled');
INSERT INTO UserProfiles VALUES
(1,'Avery Demo'),(2,'Mika Demo'),(3,'Riley Demo'),(4,'Taylor Demo'),
(5,'Jordan Demo'),(6,'River Demo'),(7,'Blair Demo'),(8,'Casey Demo');

INSERT INTO Categories VALUES
(1,'Entertainment'),(2,'Education'),(3,'Productivity'),(4,'Wellness'),(5,'News');
INSERT INTO Services (service_id,category_id,service_name) VALUES
(1,1,'Cedar Cinema'),(2,1,'Harbor Audio'),(3,2,'Atlas Lessons'),(4,2,'Orchid Books'),
(5,3,'Cloud Finch'),(6,3,'Maple Notes'),(7,4,'Hilltop Fitness'),(8,5,'Morning Compass');

INSERT INTO SubscriptionPlans VALUES
(1,1,'Studio',159.00,'TRY','Monthly'),(2,1,'Studio',1590.00,'TRY','Yearly'),
(3,2,'Listen',8.50,'USD','Monthly'),(4,2,'Listen',85.00,'USD','Yearly'),
(5,3,'Campus',12.50,'EUR','Monthly'),(6,3,'Campus',125.00,'EUR','Yearly'),
(7,4,'Reader',79.00,'TRY','Monthly'),(8,4,'Reader',790.00,'TRY','Yearly'),
(9,5,'100 GB',6.00,'USD','Monthly'),(10,5,'100 GB',60.00,'USD','Yearly'),
(11,6,'Plus',9.00,'EUR','Monthly'),(12,6,'Plus',90.00,'EUR','Yearly'),
(13,7,'Online',249.00,'TRY','Monthly'),(14,7,'Online',2490.00,'TRY','Yearly'),
(15,8,'Digital',5.00,'USD','Monthly'),(16,8,'Digital',50.00,'USD','Yearly');

INSERT INTO UserSubscriptions
(subscription_id,user_id,plan_id,start_at,next_renewal_at,agreed_price,agreed_currency,marked_as_unused)
WITH RECURSIVE numbers AS (
    SELECT 1 AS n UNION ALL SELECT n+1 FROM numbers WHERE n<24
)
SELECT n,1+MOD(n-1,8),p.plan_id,
       IF(p.billing_cycle='Monthly',@month_start - INTERVAL 7 MONTH,
                                    @month_start - INTERVAL 12 MONTH + INTERVAL IF(n=2,0,n) DAY),
       CASE WHEN n=1 THEN @seed_time + INTERVAL 12 HOUR
            WHEN n=2 THEN @month_start + INTERVAL 12 MONTH
            WHEN p.billing_cycle='Yearly' THEN
                IF(@month_start + INTERVAL n DAY > @seed_time,
                   @month_start + INTERVAL n DAY,
                   @month_start + INTERVAL 12 MONTH + INTERVAL n DAY)
            ELSE @seed_time + INTERVAL n DAY END,
       p.standard_price,p.currency,MOD(n,4)=1
FROM numbers JOIN SubscriptionPlans p ON p.plan_id=1+MOD(n-1,16);

INSERT INTO SubscriptionStatusHistory (subscription_id,new_status,changed_at)
SELECT subscription_id,'Active',start_at FROM UserSubscriptions ORDER BY subscription_id;
INSERT INTO SubscriptionStatusHistory (subscription_id,new_status,changed_at)
VALUES (5,'Paused',@seed_time - INTERVAL 2 DAY),(5,'Active',@seed_time - INTERVAL 1 DAY),
       (6,'Cancelled',@seed_time - INTERVAL 1 DAY),(14,'Paused',@seed_time - INTERVAL 1 DAY),
       (19,'Expired',@seed_time - INTERVAL 1 DAY);

INSERT INTO Payments (subscription_id,billing_period_start,paid_at,amount,currency,payment_status)
WITH RECURSIVE periods AS (
    SELECT 0 AS n UNION ALL SELECT n+1 FROM periods WHERE n<6
), bills AS (
    SELECT us.subscription_id,us.agreed_price,us.agreed_currency,periods.n,
           IF(p.billing_cycle='Monthly',DATE(us.start_at + INTERVAL periods.n MONTH),
                                       DATE(us.start_at)) AS period_start
    FROM UserSubscriptions us
    JOIN SubscriptionPlans p USING (plan_id)
    CROSS JOIN periods
    WHERE p.billing_cycle='Monthly' OR periods.n=0
)
SELECT subscription_id,period_start,period_start + INTERVAL 10 HOUR,
       IF(n<3,ROUND(agreed_price*0.90,2),agreed_price),agreed_currency,'Paid'
FROM bills ORDER BY subscription_id,period_start;

INSERT INTO PaymentReceipts (receipt_number,payment_id,issued_at)
SELECT ROW_NUMBER() OVER (ORDER BY paid_at,payment_id),payment_id,paid_at
FROM Payments WHERE payment_status='Paid';
UPDATE ReceiptSequence
SET next_number=(SELECT MAX(receipt_number)+1 FROM PaymentReceipts)
WHERE sequence_id=1;

INSERT INTO Payments (subscription_id,billing_period_start,amount,currency)
SELECT us.subscription_id,
       IF(p.billing_cycle='Monthly',@month_start,DATE(us.start_at + INTERVAL 1 YEAR)),
       us.agreed_price,us.agreed_currency
FROM UserSubscriptions us JOIN SubscriptionPlans p USING (plan_id)
WHERE us.subscription_id IN (1,2,3);

INSERT INTO Notifications (subscription_id,renewal_at,sent_at,status)
SELECT subscription_id,start_at + INTERVAL 28 DAY,start_at + INTERVAL 27 DAY,'Sent'
FROM UserSubscriptions WHERE subscription_id IN (1,3,5,7,9,11,13,15);
INSERT INTO Notifications (subscription_id,renewal_at,status)
SELECT subscription_id,next_renewal_at,
       IF(current_status='Active','Pending','Cancelled')
FROM v_subscription_details;
COMMIT;
