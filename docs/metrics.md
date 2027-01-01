# Metrics

| Metric | Meaning |
| --- | --- |
| MRR | What active subscriptions are worth per month, at the end of the month |
| ARR | MRR × 12 |
| New | MRR from customers paying for the first time |
| Expansion | Extra MRR from customers who already paid last month |
| Reactivation | MRR from customers who had left and came back |
| Contraction | MRR lost from customers who stayed |
| Churn | MRR lost from customers who left |
| Net revenue retention | Today's MRR from customers who paid 12 months ago ÷ their MRR then |
| Gross revenue retention | The same, but no customer counts for more than they paid then |
| Customer churn | Customers who left in the month ÷ customers at its start |

## How an invoice line becomes MRR

- A regular line is its amount after discounts, divided by the months it covers.
  A yearly plan counts as a twelfth of its price each month.
- A proration bills part of a period, so its value comes from the list price,
  the quantity and the discount.
- When a subscription item has several lines, the latest one counts.
- Void invoices, usage-based prices, one-off items and trials don't count.
- An unpaid invoice still counts. MRR stops when the subscription ends.

## Risk score

The score adds up warning signs, to a maximum of 100. It is a set of rules, not
a prediction. 50 or more is high risk, and 25 or more is medium.

| Sign | Points |
| --- | --- |
| Set to cancel | 60 |
| Unpaid invoice in the last 90 days | 35 for one, 50 for more |
| Moved to a cheaper plan in the last 3 months | 25 |
| Paid an invoice late in the last 180 days | 15 |

## Known limits of the Stripe import

- It reports one currency at a time.
- An upgrade shows up when Stripe invoices it. If the proration waits for the
  next invoice, so does the change in MRR.
- Prorations on tiered prices aren't counted. The import lists the prices.
- If the account has test clocks, the numbers run up to the furthest clock.
  Subscriptions without a clock can then look as if they ended.
