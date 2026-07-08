import type {
  AtRiskPayload,
  CohortPayload,
  DemoMetrics,
  MovementMonth,
} from "./metrics";

export type Insight = {
  label: string;
  value: string;
  detail: string;
  tone: "good" | "warn" | "neutral";
};

export type MovementTotals = {
  new: number;
  expansion: number;
  contraction: number;
  churn: number;
  reactivation: number;
  net: number;
};

export type CohortCellDetail = {
  cohort: string;
  ageMonth: number;
  retentionPct: number;
  retainedCustomers: number;
};

export type AccountFocus = {
  company: string;
  headline: string;
  reasonText: string;
  statusText: string;
};

type Cohort = CohortPayload["cohorts"][number];
type Account = AtRiskPayload["accounts"][number];

export function rangeMonths(months: MovementMonth[], selectedRange: number): MovementMonth[] {
  return months.slice(-selectedRange);
}

export function movementTotals(months: MovementMonth[]): MovementTotals {
  const totals = months.reduce(
    (result, month) => ({
      new: result.new + month.new,
      expansion: result.expansion + month.expansion,
      contraction: result.contraction + month.contraction,
      churn: result.churn + month.churn,
      reactivation: result.reactivation + month.reactivation,
      net: result.net + month.net_new_mrr,
    }),
    {
      new: 0,
      expansion: 0,
      contraction: 0,
      churn: 0,
      reactivation: 0,
      net: 0,
    },
  );

  return totals;
}

export function dashboardInsights(metrics: DemoMetrics): Insight[] {
  const current = metrics.overview.current;
  const latest = metrics.movement.months.at(-1);
  const topAccount = metrics.at_risk.accounts[0];
  const oldestCohort = metrics.cohorts.cohorts[0];
  const lateRetention = oldestCohort?.values.at(-1)?.retention_pct ?? 0;

  if (!latest) {
    return [];
  }

  const lostMrr = Math.abs(latest.contraction + latest.churn);

  return [
    {
      label: "Growth quality",
      value: percent(current.nrr),
      detail: `${money(latest.expansion)} expansion covered ${money(lostMrr)} in churn and contraction.`,
      tone: "good",
    },
    {
      label: "Churn pressure",
      value: percent(current.logo_churn_pct),
      detail: `${money(Math.abs(latest.churn))} churned MRR in ${monthName(latest.month)}.`,
      tone: "warn",
    },
    {
      label: "Watchlist",
      value: money(current.risk_weighted_mrr),
      detail: topAccount
        ? `${topAccount.company} leads the watchlist at ${topAccount.risk_score} risk.`
        : "No active account risk in the selected period.",
      tone: "warn",
    },
    {
      label: "Cohort signal",
      value: percent(lateRetention),
      detail: oldestCohort
        ? `${monthName(oldestCohort.cohort)} retained ${Math.round(lateRetention * 100)}% of logos.`
        : "No cohort data is available.",
      tone: "neutral",
    },
  ];
}

export function cohortCellDetail(cohort: Cohort, ageMonth: number): CohortCellDetail {
  const value = cohort.values.find((item) => item.age_month === ageMonth);

  return {
    cohort: cohort.cohort,
    ageMonth,
    retentionPct: value?.retention_pct ?? 0,
    retainedCustomers: value?.retained_customers ?? 0,
  };
}

export function accountFocus(account: Account): AccountFocus {
  const reasonText = account.reason_codes.join(", ");

  return {
    company: account.company,
    headline: `${account.risk_score} risk on ${money(account.mrr)} MRR`,
    reasonText,
    statusText:
      account.last_invoice_status === "open"
        ? "Latest invoice is still open."
        : "Latest invoice is paid.",
  };
}

export function money(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);
}

export function signedMoney(value: number): string {
  const formatted = money(Math.abs(value));
  return value < 0 ? `-${formatted}` : `+${formatted}`;
}

export function percent(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "percent",
    maximumFractionDigits: 1,
  }).format(value);
}

export function monthName(value: string): string {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    year: "2-digit",
    timeZone: "UTC",
  }).format(new Date(value));
}
