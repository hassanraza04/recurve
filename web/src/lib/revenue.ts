import { day, monthLong, percent } from "./format.ts";
import type { Cohort, Customer, Month, RiskSignal } from "./types.ts";

export const RANGES = [6, 12, 24, 0] as const;
export type Range = (typeof RANGES)[number];
export const DEFAULT_RANGE: Range = 12;

/** Zero means all time. */
export function parseRange(value: string | null): Range {
  if (value === "all") return 0;
  return RANGES.find((range) => range !== 0 && String(range) === value) ?? DEFAULT_RANGE;
}

export function rangeLabel(range: Range): string {
  return range === 0 ? "All time" : `${range} months`;
}

export function lastMonths<T>(rows: T[], range: Range): T[] {
  return range === 0 ? rows : rows.slice(-range);
}

export type Step = {
  key: string;
  label: string;
  from: number;
  to: number;
  kind: "total" | "gain" | "loss";
};

/** The bridge from the first month's opening MRR to the last month's closing MRR. */
export function bridge(months: Month[]): Step[] {
  const first = months[0];
  const last = months.at(-1);
  if (!first || !last) return [];

  const sum = (key: keyof Month) => months.reduce((total, row) => total + Number(row[key]), 0);
  const parts = [
    { key: "new", label: "New", amount: sum("new_mrr") },
    { key: "expansion", label: "Expansion", amount: sum("expansion_mrr") },
    { key: "reactivation", label: "Reactivation", amount: sum("reactivation_mrr") },
    { key: "contraction", label: "Contraction", amount: sum("contraction_mrr") },
    { key: "churn", label: "Churn", amount: sum("churned_mrr") },
  ];

  const steps: Step[] = [
    { key: "start", label: "Start", from: 0, to: first.starting_mrr, kind: "total" },
  ];
  let level = first.starting_mrr;
  for (const { key, label, amount } of parts) {
    steps.push({ key, label, from: level, to: level + amount, kind: amount < 0 ? "loss" : "gain" });
    level += amount;
  }
  steps.push({ key: "end", label: "End", from: 0, to: last.ending_mrr, kind: "total" });
  return steps;
}

/** One sentence that says what happened to MRR over the chosen months. */
export function headline(months: Month[]): string {
  const first = months[0];
  const last = months.at(-1);
  if (!first || !last) return "No revenue yet";
  const since = monthLong(first.month);
  if (first.starting_mrr === 0) return `MRR since the first payment in ${since}`;

  const growth = last.ending_mrr / first.starting_mrr - 1;
  const period = months.length === 1 ? `in ${since}` : `in ${months.length} months`;
  if (Math.abs(growth) < 0.005) return `MRR held steady ${period}`;
  return `MRR ${growth > 0 ? "grew" : "fell"} ${percent(Math.abs(growth), 0)} ${period}`;
}

export const COHORT_AGES = [0, 1, 2, 3, 4, 5, 6, 9, 12, 18, 24, 30, 36, 42, 48, 60];

export type CohortMeasure = "customers" | "revenue";

/** Retention at one age across every cohort old enough to have reached it. */
export function averageRetention(
  cohorts: Cohort[],
  age: number,
  measure: CohortMeasure,
): number | null {
  const field = measure === "customers" ? "customers" : "mrr";
  let start = 0;
  let kept = 0;
  for (const cohort of cohorts) {
    const then = cohort.ages[age];
    if (!then) continue;
    start += cohort.ages[0][field];
    kept += then[field];
  }
  return start ? kept / start : null;
}

export type CustomerFilter = "paying" | "at-risk" | "churned";

export function filterCustomers(
  customers: Customer[],
  filter: CustomerFilter,
  search: string,
): Customer[] {
  const words = search.trim().toLowerCase();
  const found = customers.filter((customer) => {
    if (words && !`${customer.name} ${customer.plan}`.toLowerCase().includes(words)) return false;
    if (filter === "churned") return customer.risk_band === "churned";
    if (filter === "at-risk") return isAtRisk(customer);
    return customer.risk_band !== "churned";
  });
  return filter === "at-risk" ? found.sort(byRisk) : found;
}

export function isAtRisk(customer: Customer): boolean {
  return customer.risk_band === "high" || customer.risk_band === "medium";
}

export function byRisk(a: Customer, b: Customer): number {
  return b.risk_score - a.risk_score || b.mrr - a.mrr;
}

export function explainSignal({ signal, at }: RiskSignal): string {
  switch (signal) {
    case "cancelling":
      return `Set to cancel on ${day(at)}`;
    case "unpaid_invoice":
      return `Invoice unpaid since ${day(at)}`;
    case "downgraded":
      return `Moved to a cheaper plan in ${monthLong(at)}`;
    case "late_payments":
      return `Paid late on the ${day(at)} invoice`;
  }
}

/** Evenly spaced round numbers from zero to just above the largest value. */
export function ticks(max: number, count = 4): number[] {
  if (max <= 0) return [0, 1];
  const rough = max / count;
  const size = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 2.5, 5, 10].map((n) => n * size).find((n) => n >= rough) ?? rough;
  const top = Math.ceil(max / step);
  return Array.from({ length: top + 1 }, (_, index) => index * step);
}
