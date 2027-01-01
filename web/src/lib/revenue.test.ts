import assert from "node:assert/strict";
import test from "node:test";

import { change, money, percent } from "./format.ts";
import {
  averageRetention,
  bridge,
  filterCustomers,
  headline,
  lastMonths,
  parseRange,
  ticks,
} from "./revenue.ts";
import type { Cohort, Customer, Month } from "./types.ts";

function month(name: string, start: number, changes: Partial<Month> = {}): Month {
  const row = {
    month: name,
    starting_mrr: start,
    new_mrr: 0,
    expansion_mrr: 0,
    reactivation_mrr: 0,
    contraction_mrr: 0,
    churned_mrr: 0,
    starting_customers: 0,
    new_customers: 0,
    reactivated_customers: 0,
    churned_customers: 0,
    ending_customers: 0,
    net_revenue_retention: null,
    gross_revenue_retention: null,
    customer_churn_rate: null,
    ...changes,
  };
  const ending_mrr =
    start +
    row.new_mrr +
    row.expansion_mrr +
    row.reactivation_mrr +
    row.contraction_mrr +
    row.churned_mrr;
  return { ...row, ending_mrr };
}

const months = [
  month("2026-01-01", 1000, { new_mrr: 300, churned_mrr: -100 }),
  month("2026-02-01", 1200, { expansion_mrr: 50, contraction_mrr: -250 }),
];

test("the bridge lands on the closing MRR", () => {
  const steps = bridge(months);
  assert.deepEqual(
    steps.map((step) => step.to),
    [1000, 1300, 1350, 1350, 1100, 1000, 1000],
  );
  assert.equal(steps.at(-2)?.to, steps.at(-1)?.to);
});

test("the headline follows the data", () => {
  assert.equal(headline(months), "MRR held steady in 2 months");
  assert.equal(headline(months.slice(0, 1)), "MRR grew 20% in January 2026");
  assert.equal(headline(months.slice(1)), "MRR fell 17% in February 2026");
  assert.equal(
    headline([month("2026-01-01", 0, { new_mrr: 10 })]),
    "MRR since the first payment in January 2026",
  );
  assert.equal(headline([]), "No revenue yet");
});

test("ranges come from the address and ignore nonsense", () => {
  assert.equal(parseRange("24"), 24);
  assert.equal(parseRange("all"), 0);
  assert.equal(parseRange("0"), 12);
  assert.equal(parseRange("x"), 12);
  assert.equal(parseRange(null), 12);
  assert.equal(lastMonths([1, 2, 3], 0).length, 3);
});

test("average retention skips cohorts that are too young", () => {
  const age = (customers: number, index: number) => ({
    months_since_start: index,
    customers,
    mrr: customers * 10,
    customer_retention: 0,
    revenue_retention: 0,
  });
  const cohorts: Cohort[] = [
    { month: "2026-01-01", ages: [10, 8].map(age) },
    { month: "2026-02-01", ages: [90].map(age) },
  ];
  assert.equal(averageRetention(cohorts, 1, "customers"), 0.8);
  assert.equal(averageRetention(cohorts, 2, "customers"), null);
});

test("customer filters", () => {
  const customer = (name: string, risk_band: Customer["risk_band"], risk_score = 0) =>
    ({ name, plan: "Growth", risk_band, risk_score, mrr: 1 }) as Customer;
  const all = [
    customer("Alder Books", "none"),
    customer("Birch Yoga", "medium", 35),
    customer("Cedar Legal", "high", 60),
    customer("Dovetail Cycles", "churned"),
  ];
  const names = (...args: Parameters<typeof filterCustomers>) =>
    filterCustomers(...args).map((row) => row.name);
  assert.deepEqual(names(all, "at-risk", ""), ["Cedar Legal", "Birch Yoga"]);
  assert.deepEqual(names(all, "churned", ""), ["Dovetail Cycles"]);
  assert.deepEqual(names(all, "paying", " BIRCH "), ["Birch Yoga"]);
});

test("axis ticks are round and cover the data", () => {
  assert.deepEqual(ticks(70_606), [0, 20_000, 40_000, 60_000, 80_000]);
  assert.deepEqual(ticks(0), [0, 1]);
});

test("formatting", () => {
  assert.equal(money(1234.5, "usd"), "$1,235");
  assert.equal(change(-20, "usd"), "\u2212$20");
  assert.equal(change(0, "usd"), "$0");
  assert.equal(percent(null), "Not yet");
});
