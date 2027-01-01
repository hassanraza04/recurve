"use client";

import { Bridge } from "@/components/bridge";
import { MonthlyChanges } from "@/components/monthly-changes";
import { RangeChoice } from "@/components/range-choice";
import { withRange, type RangeProps } from "@/components/with-range";
import { change, money, monthShort } from "@/lib/format";
import { lastMonths } from "@/lib/revenue";
import type { Month } from "@/lib/types";

type Props = { currency: string; months: Month[] };

const columns = [
  ["New", "new_mrr"],
  ["Expansion", "expansion_mrr"],
  ["Reactivation", "reactivation_mrr"],
  ["Contraction", "contraction_mrr"],
  ["Churn", "churned_mrr"],
] as const;

function MovementView({ currency, months, range, onRange }: Props & RangeProps) {
  const visible = lastMonths(months, range);
  const first = visible[0];
  const last = visible.at(-1);

  return (
    <>
      <div className="page-head">
        <h1>
          {first && last
            ? `From ${money(first.starting_mrr, currency)} to ${money(last.ending_mrr, currency)}`
            : "No revenue yet"}
        </h1>
        <RangeChoice onChange={onRange} value={range} />
      </div>
      {first && last ? (
        <>
          <section>
            <h2>Where the change came from</h2>
            <Bridge currency={currency} months={visible} />
          </section>
          <section>
            <h2>Gained and lost each month</h2>
            <MonthlyChanges currency={currency} months={visible} />
          </section>
          <section>
            <h2>Every month in numbers</h2>
            <div className="scroll" role="region" aria-label="Monthly movement table" tabIndex={0}>
              <table className="data">
                <thead>
                  <tr>
                    <th scope="col">Month</th>
                    <th scope="col">Start</th>
                    {columns.map(([label]) => (
                      <th key={label} scope="col">
                        {label}
                      </th>
                    ))}
                    <th scope="col">End</th>
                  </tr>
                </thead>
                <tbody>
                  {visible.toReversed().map((row) => (
                    <tr key={row.month}>
                      <th scope="row">{monthShort(row.month)}</th>
                      <td>{money(row.starting_mrr, currency)}</td>
                      {columns.map(([label, key]) => (
                        <td data-zero={row[key] === 0 || undefined} key={label}>
                          {change(row[key], currency)}
                        </td>
                      ))}
                      <td>
                        <strong>{money(row.ending_mrr, currency)}</strong>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      ) : null}
    </>
  );
}

export const Movement = withRange<Props>(MovementView);
