"use client";

import Link from "next/link";

import { RangeChoice } from "@/components/range-choice";
import { Trend } from "@/components/trend";
import { withRange, type RangeProps } from "@/components/with-range";
import { change, money, monthLong, percent, plural } from "@/lib/format";
import { explainSignal, headline, lastMonths } from "@/lib/revenue";
import type { Customer, Month } from "@/lib/types";

type Props = {
  currency: string;
  months: Month[];
  watch: Pick<Customer, "id" | "name" | "mrr" | "risk_signals">[];
  atRiskCount: number;
  atRiskMrr: number;
};

function OverviewView({
  currency,
  months,
  watch,
  atRiskCount,
  atRiskMrr,
  range,
  onRange,
}: Props & RangeProps) {
  const visible = lastMonths(months, range);
  const now = months.at(-1);
  if (!now) {
    return (
      <div className="page-head">
        <h1>No revenue yet</h1>
        <p>This account has no paid subscriptions. Import again once one has been billed.</p>
      </div>
    );
  }

  return (
    <>
      <div className="page-head">
        <h1>{headline(visible)}</h1>
        <RangeChoice onChange={onRange} value={range} />
      </div>

      <dl className="figures">
        <Figure
          label="MRR"
          note={`${change(now.ending_mrr - now.starting_mrr, currency)} in ${monthLong(now.month)}`}
          value={money(now.ending_mrr, currency)}
        />
        <Figure label="ARR" note="MRR times twelve" value={money(now.ending_mrr * 12, currency)} />
        <Figure
          label="Net revenue retention"
          note="Last year’s customers, with upgrades"
          value={percent(now.net_revenue_retention)}
        />
        <Figure
          label="Gross revenue retention"
          note="Last year’s customers, without upgrades"
          value={percent(now.gross_revenue_retention)}
        />
        <Figure
          label="Customer churn"
          note={`${now.churned_customers} of ${now.starting_customers} left in ${monthLong(now.month)}`}
          value={percent(now.customer_churn_rate)}
        />
      </dl>

      <section>
        <h2>Monthly recurring revenue</h2>
        <Trend
          currency={currency}
          label="Monthly recurring revenue"
          points={visible.map((row) => ({
            month: row.month,
            value: row.ending_mrr,
            note: plural(row.ending_customers, "customer"),
          }))}
        />
      </section>

      <div className="columns">
        <section>
          <h2>What changed in {monthLong(now.month)}</h2>
          <table className="ledger">
            <tbody>
              <tr>
                <th scope="row">Started at</th>
                <td>{money(now.starting_mrr, currency)}</td>
              </tr>
              {(
                [
                  ["New", now.new_mrr, now.new_customers],
                  ["Expansion", now.expansion_mrr, null],
                  ["Reactivation", now.reactivation_mrr, now.reactivated_customers],
                  ["Contraction", now.contraction_mrr, null],
                  ["Churn", now.churned_mrr, now.churned_customers],
                ] as const
              ).map(([label, amount, customers]) => (
                <tr key={label}>
                  <th scope="row">
                    {label}
                    {customers ? <small>{plural(customers, "customer")}</small> : null}
                  </th>
                  <td>{change(amount, currency)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <th scope="row">Ended at</th>
                <td>{money(now.ending_mrr, currency)}</td>
              </tr>
            </tfoot>
          </table>
        </section>

        <section>
          <h2>Customers who might leave</h2>
          {watch.length ? (
            <>
              <ul className="watch">
                {watch.map((customer) => (
                  <li key={customer.id}>
                    <Link href={`/customers/?show=at-risk&id=${customer.id}`}>
                      <span>{customer.name}</span>
                      <span>{money(customer.mrr, currency)}</span>
                      <small>{explainSignal(customer.risk_signals[0])}</small>
                    </Link>
                  </li>
                ))}
              </ul>
              <p>
                <Link href="/customers/?show=at-risk">
                  See all {atRiskCount}, worth {money(atRiskMrr, currency)} a month
                </Link>
              </p>
            </>
          ) : (
            <p>Nobody is showing warning signs right now.</p>
          )}
        </section>
      </div>
    </>
  );
}

function Figure({ label, value, note }: { label: string; value: string; note: string }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>
        {value}
        <small>{note}</small>
      </dd>
    </div>
  );
}

export const Overview = withRange<Props>(OverviewView);
