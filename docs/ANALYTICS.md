# Seed and analytics evidence

The seed uses fictional example.test accounts with disabled password hashes, eight fictional providers, 16 paired Monthly/Yearly plans, TRY/USD/EUR, and 24 tracked subscriptions. Monthly subscriptions have seven historical payment periods with a seeded change from 90% to the current agreed price. Yearly subscriptions have one recorded anniversary period. Three Pending records permit correction and race-condition demonstrations. Initial and later lifecycle events exercise Active, Paused, Cancelled and Expired. There are historic Sent reminders, current reminders, and an active marked-unused subscription due within twelve hours of seeding.

| Base table | Rows |
| --- | ---: |
| Users | 8 |
| UserProfiles | 8 |
| Categories | 5 |
| Services | 8 |
| SubscriptionPlans | 16 |
| UserSubscriptions | 24 |
| SubscriptionStatusHistory | 29 |
| Payments | 99 |
| Notifications | 32 |
| ReceiptSequence | 1 |
| PaymentReceipts | 96 |
| Total | 326 |

These counts were observed before the tests mutated transactions. The seed uses UTC-relative dates and its three Pending rows use canonical period starts. The monthly and category Views group Paid records by the recorded payment date. See the [Phase 3 MySQL result sets](evidence/phase3-seed-query-results.txt) and [suite run](evidence/phase3-mysql-integration.txt).

| Query | Technique and meaning | Observed rows |
| --- | --- | ---: |
| Q01 | Monthly View totals Paid amounts by account and currency. | 64 |
| Q02 | Category joins and aggregate totals per year and currency. | 16 |
| Q03 | Recursive calendar CTE fills missing intermediate months, then LAG calculates the previous month's delta. | 64 |
| Q04 | CTE derives annualized active cost, DENSE_RANK assigns ties within each account/currency. | 21 |
| Q05 | Ordered SUM window resets by year/account/currency. | 64 |
| Q06 | CTE annualizes active subscriptions with the manual unused flag. | 4 |
| Q07 | Upcoming-View schedule for the next 30 days, with projected amount. | 20 |
| Q08 | LAG finds changes between successive confirmed prices in the same currency. | 12 |
| Q09 | Two locking reads under one transaction, then rollback. | 1 and 1 |

For example, Q01 observed 286.20 TRY across two payments for user 1 in May 2026 and 318.00 TRY across two payments in August. The separate USD series was 5.40 in May and 6.00 in August. Q03 has a NULL delta for each first observed month. No exchange rate is assumed. The 30-day window and results can differ on other execution dates.
