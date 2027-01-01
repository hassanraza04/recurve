import type { Metadata } from "next";

import { getSources } from "@/lib/data";
import { plural } from "@/lib/format";

export const metadata: Metadata = { title: "Definitions" };

const metrics = [
  [
    "MRR",
    "What active subscriptions are worth per month, measured at the end of each month. A yearly plan counts as a twelfth of its price. Discounts are taken off. Usage charges, one-off items and trials are left out.",
  ],
  ["ARR", "MRR times twelve."],
  ["New", "MRR from customers paying for the first time."],
  ["Expansion", "Extra MRR from upgrades, added seats and discounts that ended."],
  ["Reactivation", "MRR from customers who left and came back."],
  ["Contraction", "MRR lost when customers stay but pay less."],
  [
    "Churn",
    "MRR lost when customers stop paying. An unpaid invoice alone is not churn. It counts when the subscription ends.",
  ],
  [
    "Net revenue retention",
    "Take everyone who paid twelve months ago. This is what they pay now, divided by what they paid then. New customers don’t count.",
  ],
  [
    "Gross revenue retention",
    "The same group, but no customer counts for more than they paid twelve months ago. It can’t go above 100%.",
  ],
  [
    "Customer churn",
    "Customers who left during the month, divided by customers at the start of it.",
  ],
];

const signals = [
  ["Set to cancel", "60 points"],
  ["Unpaid invoice in the last 90 days", "35 points, plus 15 for a second"],
  ["Moved to a cheaper plan in the last 3 months", "25 points"],
  ["Paid an invoice late in the last 180 days", "15 points"],
];

export default async function Page() {
  const sources = await getSources();
  const layers = [
    { title: "Billing data", layer: "raw" },
    { title: "Finished tables", layer: "marts" },
  ];

  return (
    <>
      <div className="page-head">
        <h1>What the numbers mean</h1>
      </div>
      <section>
        <h2>Metrics</h2>
        <dl className="terms">
          {metrics.map(([term, meaning]) => (
            <div key={term}>
              <dt>{term}</dt>
              <dd>{meaning}</dd>
            </div>
          ))}
        </dl>
      </section>
      <section>
        <h2>Risk score</h2>
        <p>
          The score adds up warning signs in the billing data, to a maximum of 100. It is a set of
          rules, not a prediction. 50 or more is high risk, and 25 or more is medium.
        </p>
        <table className="ledger narrow">
          <tbody>
            {signals.map(([signal, points]) => (
              <tr key={signal}>
                <th scope="row">{signal}</th>
                <td>{points}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section>
        <h2>Where they come from</h2>
        <p>
          Every metric is calculated once, in SQL, from invoice lines. The tables are checked on
          each build, and the build fails if a month’s movements don’t add up.
        </p>
        <div className="columns">
          {layers.map(({ title, layer }) => (
            <table className="ledger" key={layer}>
              <caption>{title}</caption>
              <tbody>
                {sources
                  .filter((source) => source.layer === layer)
                  .map((source) => (
                    <tr key={source.name}>
                      <th scope="row">
                        <code>{source.name}</code>
                      </th>
                      <td>{plural(source.rows, "row")}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          ))}
        </div>
      </section>
    </>
  );
}
