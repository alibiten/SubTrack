USE subtrack;
SET time_zone = '+00:00';

-- Q01 | Monthly actual spending.
SELECT * FROM v_monthly_confirmed_spending
ORDER BY user_id,spending_month,currency;

-- Q02 | Confirmed category costs by calendar year.
SELECT * FROM v_category_confirmed_spending
ORDER BY user_id,spending_year,currency,confirmed_total DESC,category_id;

-- Q03 | Month-over-month difference. Generate the intervening calendar months
-- so a gap contributes zero rather than comparing nonconsecutive months.
WITH RECURSIVE bounds AS (
    SELECT user_id,currency,
           STR_TO_DATE(CONCAT(MIN(spending_month),'01'),'%Y%m%d') AS first_month,
           STR_TO_DATE(CONCAT(MAX(spending_month),'01'),'%Y%m%d') AS last_month
    FROM v_monthly_confirmed_spending GROUP BY user_id,currency
), months AS (
    SELECT user_id,currency,first_month AS month_start,last_month FROM bounds
    UNION ALL
    SELECT user_id,currency,month_start + INTERVAL 1 MONTH,last_month
    FROM months WHERE month_start<last_month
), series AS (
    SELECT m.user_id,m.currency,m.month_start,COALESCE(s.confirmed_total,0) AS total
    FROM months m LEFT JOIN v_monthly_confirmed_spending s
      ON s.user_id=m.user_id AND s.currency=m.currency
     AND s.spending_month=EXTRACT(YEAR_MONTH FROM m.month_start)
)
SELECT *,total-LAG(total) OVER (PARTITION BY user_id,currency ORDER BY month_start) AS change_amount
FROM series ORDER BY user_id,currency,month_start;

-- Q04 | Active subscription cost rank, normalized to an annual projection.
WITH annual_cost AS (
    SELECT user_id,subscription_id,service_name,plan_name,agreed_currency AS currency,
           agreed_price * IF(billing_cycle='Monthly',12,1) AS projected_annual_cost
    FROM v_subscription_details WHERE current_status='Active'
)
SELECT *,DENSE_RANK() OVER (
    PARTITION BY user_id,currency ORDER BY projected_annual_cost DESC
) AS cost_rank
FROM annual_cost ORDER BY user_id,currency,cost_rank,subscription_id;

-- Q05 | Running confirmed expenditure within each calendar year.
SELECT user_id,currency,spending_month,confirmed_total,
       SUM(confirmed_total) OVER (
          PARTITION BY user_id,currency,FLOOR(spending_month/100)
          ORDER BY spending_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS cumulative_confirmed
FROM v_monthly_confirmed_spending ORDER BY user_id,currency,spending_month;

-- Q06 | Annualized projected costs of active subscriptions marked unused.
WITH unused_cost AS (
    SELECT user_id,agreed_currency AS currency,
           agreed_price * IF(billing_cycle='Monthly',12,1) AS projected_year
    FROM v_active_unused_subscriptions
)
SELECT user_id,currency,COUNT(*) AS subscriptions,SUM(projected_year) AS projected_annual_cost
FROM unused_cost GROUP BY user_id,currency ORDER BY user_id,currency;

-- Q07 | Next 30 days of projected renewals.
SELECT * FROM v_upcoming_renewals
WHERE next_renewal_at < UTC_TIMESTAMP(6) + INTERVAL 30 DAY
ORDER BY next_renewal_at,subscription_id;

-- Q08 | Compare successive confirmed billing periods in the same currency.
WITH price_history AS (
    SELECT d.user_id,d.subscription_id,d.service_name,p.currency,p.billing_period_start,p.amount,
           LAG(p.amount) OVER (
               PARTITION BY p.subscription_id,p.currency ORDER BY p.billing_period_start
           ) AS previous_amount
    FROM Payments p JOIN v_subscription_details d USING (subscription_id)
    WHERE p.payment_status='Paid'
)
SELECT *,amount-previous_amount AS price_change FROM price_history
WHERE previous_amount IS NOT NULL AND amount <> previous_amount
ORDER BY user_id,subscription_id,currency,billing_period_start;

-- Q09 | Non-mutating transaction example on a seeded subscription.
-- Application and two-session demo perform the write under this same parent lock.
START TRANSACTION;
SELECT subscription_id FROM UserSubscriptions WHERE subscription_id=1 AND user_id=1 FOR UPDATE;
SELECT payment_id,billing_period_start,payment_status
FROM Payments WHERE subscription_id=1
  AND billing_period_start=CAST(DATE_FORMAT(UTC_DATE(),'%Y-%m-01') AS DATE) FOR UPDATE;
ROLLBACK;
