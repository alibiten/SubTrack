# Normalization proofs

Write X → Y for “equal X values imply equal Y values in every legal instance.” The analysis uses declared keys and the business rules. Catalogue joins, current status and reporting totals are separate from base relations. All fields hold individual scalar values per row, and the event collections live in separate tables. This supplies 1NF in the relations below. An equality caused by today's seed alone is insufficient to establish an FD.

## SubscriptionPlans

Let P = plan_id, S = service_id, N = plan_name, B = billing_cycle, A = standard_price and C = currency. The FD basis is P → SNBAC and SNB → P, with decomposition into individual RHS attributes. Both keys are declared and mandatory. P⁺ = SNBACP and (SNB)⁺ = PSNBAC. Removing any member of SNB leaves neither determining set. Multiple cycles may share a name at one service, and the same names or cycles can appear at different services. Thus {P} and {S,N,B} are exactly the candidate keys under this basis.

The nonprime attributes A and C have no partial FD on a proper subset of SNB, and the other key is unary, so 2NF holds. There are no nonkey determinants of A or C in the basis. Any set that cannot initially apply a basis FD stays unchanged under closure. Therefore every nontrivial FD has a superkey determinant, proving BCNF and hence 3NF.

## Payments

Let I = payment_id, S = subscription_id, D = billing_period_start and V = {paid_at, amount, currency, payment_status}. The FD basis is I → SDV and SD → I. The closures of I and SD are the full heading. S can repeat over billing periods, and the same period can repeat across subscriptions. Neither S nor D determines I or any V attribute through the basis. The candidate keys are {I} and {S,D}. This gives 2NF since nonprime V attributes depend on whole keys.

There is no status → paid_at FD. Multiple Paid rows may have different actual payment dates. The conditional NULL constraint limits valid rows for other statuses while the FD must hold over the entire relation. A particular billing period may be paid early or late, so its start does not determine paid_at. Amount and currency are captured at confirmation and can differ across periods or from the subscription's current price. Any nontrivial FD in the stated basis or its closure requires I or SD in its determinant, so Payments is BCNF and 3NF.

## UserSubscriptions

Let I = subscription_id and V = {user_id, plan_id, start_at, next_renewal_at, agreed_price, agreed_currency, marked_as_unused}. The FD basis is I → V. I⁺ is the full heading. No set excluding I expands under this basis. In particular, duplicate plans per user are allowed, even with equal terms and dates. The only candidate key is {I}. It is unary, so 2NF holds. The renewal ordering constraint is an inequality and does not fix one date from the other. User and plan keys determine attributes in their respective relations, while agreed terms can vary for subscriptions to the same plan. All nontrivial determinants contain I, giving BCNF and 3NF.

## Notifications

Let I = notification_id, S = subscription_id, R = renewal_at and V = {sent_at, status}. The FD basis is I → SRV and SR → I. Both I and SR close over the full heading. Both S and R are required in the natural key because one subscription can renew multiple times and different subscriptions can renew at the same time. The candidates are {I} and {S,R}. The table is in 1NF and every nonprime attribute depends on the whole of each candidate key. The conditional sent-at rule permits distinct timestamps for Sent and permits different unsent statuses with NULL timestamps, so there is no additional global FD between these attributes. All nontrivial FDs under this basis have a superkey determinant, giving 2NF, 3NF and BCNF. The final schema removed the constant notification_type and calculates scheduled_at in a View.
