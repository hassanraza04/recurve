"use client";

import { useState } from "react";

import { Choice } from "@/components/choice";
import { RangeChoice } from "@/components/range-choice";
import { withRange, type RangeProps } from "@/components/with-range";
import { money, monthShort, percent, plural } from "@/lib/format";
import { averageRetention, COHORT_AGES, lastMonths, type CohortMeasure } from "@/lib/revenue";
import type { Cohort } from "@/lib/types";

type Props = { currency: string; cohorts: Cohort[] };

function CohortsView({ currency, cohorts, range, onRange }: Props & RangeProps) {
  const [measure, setMeasure] = useState<CohortMeasure>("customers");
  const visible = lastMonths(cohorts, range);
  const oldest = Math.max(0, ...visible.map((cohort) => cohort.ages.length - 1));
  const ages = COHORT_AGES.filter((age) => age <= oldest);
  // The title quotes the longest span that at least half of the groups have reached.
  const checkpoint =
    ages.findLast(
      (age) => visible.filter((cohort) => cohort.ages[age]).length * 2 >= visible.length,
    ) ?? 0;
  const kept = averageRetention(visible, checkpoint, measure);

  return (
    <>
      <div className="page-head">
        <h1>
          {kept === null || checkpoint === 0
            ? "How long customers stay"
            : measure === "customers"
              ? `${percent(kept, 0)} still pay after ${plural(checkpoint, "month")}`
              : `Revenue at ${percent(kept, 0)} after ${plural(checkpoint, "month")}`}
        </h1>
        <RangeChoice onChange={onRange} value={range} />
      </div>
      <section>
        <div className="section-head">
          <h2>Retention by starting month</h2>
          <Choice
            label="Measure"
            onChange={setMeasure}
            options={[
              { value: "customers", label: "Customers" },
              { value: "revenue", label: "Revenue" },
            ]}
            value={measure}
          />
        </div>
        <p>
          Each row is the group of customers who first paid in that month.{" "}
          {measure === "customers"
            ? "Cells show the share still paying."
            : "Cells show what the group pays now against its first month. Upgrades can push it above 100%."}
        </p>
        <div className="scroll" role="region" aria-label="Cohort retention table" tabIndex={0}>
          <table className="heatmap">
            <thead>
              <tr>
                <th scope="col">First paid</th>
                <th scope="col">{measure === "customers" ? "Customers" : "MRR"}</th>
                {ages.map((age) => (
                  <th key={age} scope="col">
                    {age === 0 ? "Start" : `${age} mo`}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr className="average">
                <th scope="row">Average</th>
                <td />
                {ages.map((age) => (
                  <Cell key={age} value={averageRetention(visible, age, measure)} />
                ))}
              </tr>
              {visible.toReversed().map((cohort) => (
                <tr key={cohort.month}>
                  <th scope="row">{monthShort(cohort.month)}</th>
                  <td>
                    {measure === "customers"
                      ? cohort.ages[0].customers
                      : money(cohort.ages[0].mrr, currency)}
                  </td>
                  {ages.map((age) => {
                    const then = cohort.ages[age];
                    if (!then) return <td key={age} />;
                    return (
                      <Cell
                        detail={`${plural(then.customers, "customer")} paying ${money(then.mrr, currency)} after ${plural(age, "month")}`}
                        key={age}
                        value={
                          measure === "customers" ? then.customer_retention : then.revenue_retention
                        }
                      />
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}

function Cell({ value, detail }: { value: number | null; detail?: string }) {
  if (value === null) return <td />;
  // Most retention sits between 50% and 100%, so the color scale covers that span
  // and changes fastest near the top.
  const strength = Math.min(1, Math.max(0, (value - 0.5) / 0.5)) ** 2;
  return (
    <td
      className="cell"
      data-strong={strength > 0.8 || undefined}
      style={{ "--strength": `${Math.round(8 + strength * 92)}%` } as React.CSSProperties}
      title={detail}
    >
      {percent(value, 0)}
    </td>
  );
}

export const Cohorts = withRange<Props>(CohortsView);
