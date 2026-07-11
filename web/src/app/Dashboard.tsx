"use client";

import { useMemo, useState } from "react";

import {
  accountFocus,
  cohortCellDetail,
  dashboardInsights,
  money,
  monthName,
  movementTotals,
  percent,
  rangeMonths,
  signedMoney,
} from "@/lib/dashboard";
import type { AtRiskPayload, CohortPayload, DemoMetrics, MovementMonth } from "@/lib/metrics";

type View = "overview" | "movement" | "cohorts" | "at-risk" | "lineage";
type RangeOption = 3 | 6 | 12;
type RiskFilter = "all" | "high" | "medium";

type MetricKey =
  | "MRR"
  | "ARR"
  | "Net New MRR"
  | "NRR"
  | "GRR"
  | "Logo Churn"
  | "MRR at Risk";

type Account = AtRiskPayload["accounts"][number];
type Cohort = CohortPayload["cohorts"][number];

const views: { id: View; label: string }[] = [
  { id: "overview", label: "Overview" },
  { id: "movement", label: "Movement" },
  { id: "cohorts", label: "Cohorts" },
  { id: "at-risk", label: "At-risk" },
  { id: "lineage", label: "Lineage" },
];

const viewCopy: Record<View, { kicker: string; title: string; detail: string }> = {
  overview: {
    kicker: "Overview",
    title: "Revenue health",
    detail: "MRR, growth quality, account risk, and source detail in one place.",
  },
  movement: {
    kicker: "Movement",
    title: "MRR waterfall",
    detail: "Track exactly how new, expansion, contraction, churn, and reactivation reconcile.",
  },
  cohorts: {
    kicker: "Cohorts",
    title: "Retention by signup month",
    detail: "Inspect cohort decay month by month and see retained logo counts.",
  },
  "at-risk": {
    kicker: "At-risk",
    title: "Accounts to watch",
    detail: "Prioritize customers using failed invoices, recent contraction, and MRR exposure.",
  },
  lineage: {
    kicker: "Lineage",
    title: "Metric sources",
    detail: "Follow dashboard numbers back to raw Stripe-shaped rows and dbt marts.",
  },
};

const metricSources: Record<MetricKey, { table: string; definition: string }> = {
  MRR: {
    table: "fct_mrr_monthly",
    definition: "End-of-month active recurring revenue from active subscriptions.",
  },
  ARR: {
    table: "fct_mrr_monthly",
    definition: "Current MRR multiplied by twelve.",
  },
  "Net New MRR": {
    table: "fct_mrr_monthly",
    definition: "New plus expansion minus contraction minus churn plus reactivation.",
  },
  NRR: {
    table: "fct_mrr_monthly",
    definition: "Current cohort revenue divided by the prior cohort base.",
  },
  GRR: {
    table: "fct_mrr_monthly",
    definition: "Retained revenue before expansion divided by the prior revenue base.",
  },
  "Logo Churn": {
    table: "dim_customer",
    definition: "Churned logos divided by starting active logos.",
  },
  "MRR at Risk": {
    table: "mart_risk_scores",
    definition: "Risk-weighted active MRR from invoice and contraction signals.",
  },
};

export function Dashboard({ metrics }: { metrics: DemoMetrics }) {
  const [activeView, setActiveView] = useState<View>("overview");
  const [range, setRange] = useState<RangeOption>(12);
  const [selectedMetric, setSelectedMetric] = useState<MetricKey>("MRR");
  const [selectedAccount, setSelectedAccount] = useState<Account | null>(
    metrics.at_risk.accounts[0] ?? null,
  );
  const [selectedCohort, setSelectedCohort] = useState<{
    cohort: Cohort;
    ageMonth: number;
  } | null>(() => {
    const cohort = metrics.cohorts.cohorts[0];
    return cohort ? { cohort, ageMonth: Math.min(3, cohort.values.length - 1) } : null;
  });
  const [riskFilter, setRiskFilter] = useState<RiskFilter>("all");

  const current = metrics.overview.current;
  const visibleMonths = useMemo(() => rangeMonths(metrics.movement.months, range), [metrics, range]);
  const totals = useMemo(() => movementTotals(visibleMonths), [visibleMonths]);
  const insights = useMemo(() => dashboardInsights(metrics), [metrics]);
  const filteredAccounts = metrics.at_risk.accounts.filter((account) =>
    riskFilter === "all" ? true : account.risk_band === riskFilter,
  );
  const selectedCohortDetail = selectedCohort
    ? cohortCellDetail(selectedCohort.cohort, selectedCohort.ageMonth)
    : null;
  const activeCopy = viewCopy[activeView];

  return (
    <main className="min-h-dvh bg-paper text-ink">
      <div className="grid min-h-dvh lg:grid-cols-[260px_1fr]">
        <aside className="border-b border-grey-200 bg-ink text-paper lg:border-b-0 lg:border-r lg:border-grey-800">
          <div className="flex h-full flex-col px-5 py-5">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-lg border border-grey-700 bg-grey-900 font-mono text-lg">
                R
              </div>
              <div>
                <p className="font-mono text-sm uppercase text-paper">Recurve</p>
                <p className="text-sm text-grey-300">Revenue control room</p>
              </div>
            </div>

            <nav className="mt-8 flex gap-2 overflow-x-auto lg:flex-col lg:overflow-visible">
              {views.map((view) => (
                <button
                  className={[
                    "rounded-lg px-3 py-2 text-left text-sm transition",
                    "active:translate-y-px",
                    activeView === view.id
                      ? "bg-paper text-ink"
                      : "text-grey-300 hover:bg-grey-800 hover:text-paper",
                  ].join(" ")}
                  key={view.id}
                  onClick={() => setActiveView(view.id)}
                  type="button"
                >
                  {view.label}
                </button>
              ))}
            </nav>

            <div className="mt-8 grid grid-cols-3 gap-2 lg:grid-cols-1">
              <StatusPill label="Tenant" value={metrics.tenant_id} />
              <StatusPill label="Mode" value="Static demo" />
              <StatusPill label="Fresh" value={monthName(metrics.overview.as_of_month)} />
            </div>

            <div className="mt-auto hidden border-t border-grey-800 pt-5 text-sm leading-6 text-grey-300 lg:block">
              Built from Stripe-shaped raw rows, dbt marts, and exported read-only metrics.
            </div>
          </div>
        </aside>

        <section className="min-w-0">
          <header className="sticky top-0 z-20 border-b border-grey-200 bg-paper/95 px-4 py-3 backdrop-blur sm:px-6 lg:px-8">
            <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
              <div className="max-w-3xl">
                <p className="text-sm text-grey-500">{activeCopy.kicker}</p>
                <h1 className="text-2xl font-semibold text-ink">{activeCopy.title}</h1>
                <p className="mt-1 text-sm leading-6 text-grey-600">{activeCopy.detail}</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <SegmentedControl
                  label="Range"
                  options={[3, 6, 12]}
                  selected={range}
                  onSelect={(value) => setRange(value)}
                />
                <button
                  className="rounded-lg border border-ink bg-ink px-4 py-2 text-sm text-paper transition active:translate-y-px"
                  onClick={() => setActiveView("lineage")}
                  type="button"
                >
                  View sources
                </button>
              </div>
            </div>
          </header>

          <div className="px-4 py-5 sm:px-6 lg:px-8">
            {activeView === "overview" ? (
              <OverviewView
                current={current}
                insights={insights}
                metrics={metrics}
                selectedMetric={selectedMetric}
                setActiveView={setActiveView}
                setSelectedAccount={setSelectedAccount}
                setSelectedMetric={setSelectedMetric}
                visibleMonths={visibleMonths}
              />
            ) : null}

            {activeView === "movement" ? (
              <MovementView months={visibleMonths} range={range} totals={totals} />
            ) : null}

            {activeView === "cohorts" ? (
              <CohortsView
                cohorts={metrics.cohorts.cohorts}
                selectedDetail={selectedCohortDetail}
                selectedCohort={selectedCohort}
                setSelectedCohort={setSelectedCohort}
              />
            ) : null}

            {activeView === "at-risk" ? (
              <RiskView
                accounts={filteredAccounts}
                riskFilter={riskFilter}
                selectedAccount={selectedAccount}
                setRiskFilter={setRiskFilter}
                setSelectedAccount={setSelectedAccount}
              />
            ) : null}

            {activeView === "lineage" ? (
              <LineageView metrics={metrics} selectedMetric={selectedMetric} />
            ) : null}
          </div>
        </section>
      </div>
    </main>
  );
}

function OverviewView({
  current,
  insights,
  metrics,
  selectedMetric,
  setActiveView,
  setSelectedAccount,
  setSelectedMetric,
  visibleMonths,
}: {
  current: DemoMetrics["overview"]["current"];
  insights: ReturnType<typeof dashboardInsights>;
  metrics: DemoMetrics;
  selectedMetric: MetricKey;
  setActiveView: (view: View) => void;
  setSelectedAccount: (account: Account) => void;
  setSelectedMetric: (metric: MetricKey) => void;
  visibleMonths: MovementMonth[];
}) {
  const topRisk = metrics.at_risk.accounts.slice(0, 4);

  return (
    <div className="space-y-5">
      <section className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="MRR"
          value={money(current.mrr)}
          detail={`${current.active_customers} active customers`}
          selected={selectedMetric === "MRR"}
          tone="neutral"
          onClick={() => setSelectedMetric("MRR")}
        />
        <MetricCard
          label="ARR"
          value={money(current.arr)}
          detail="Annualized run rate"
          selected={selectedMetric === "ARR"}
          tone="neutral"
          onClick={() => setSelectedMetric("ARR")}
        />
        <MetricCard
          label="Net New MRR"
          value={signedMoney(current.net_new_mrr)}
          detail="Latest month movement"
          selected={selectedMetric === "Net New MRR"}
          tone="good"
          onClick={() => setSelectedMetric("Net New MRR")}
        />
        <MetricCard
          label="Logo Churn"
          value={percent(current.logo_churn_pct)}
          detail="Latest monthly logo churn"
          selected={selectedMetric === "Logo Churn"}
          tone="warn"
          onClick={() => setSelectedMetric("Logo Churn")}
        />
      </section>

      <section className="grid gap-5 xl:grid-cols-[1.45fr_0.75fr]">
        <Panel>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div>
              <p className="text-sm text-grey-500">Recurring revenue trend</p>
              <h2 className="mt-1 text-xl font-semibold">MRR expanded through noisy movement.</h2>
            </div>
            <div className="rounded-lg bg-grey-50 px-3 py-2 font-mono text-sm text-signal-ink">
              {signedMoney(current.net_new_mrr)}
            </div>
          </div>
          <TrendChart months={visibleMonths} />
        </Panel>

        <Panel>
          <p className="text-sm text-grey-500">Metric lineage</p>
          <h2 className="mt-1 text-xl font-semibold">{selectedMetric}</h2>
          <p className="mt-4 text-sm leading-6 text-grey-600">
            {metricSources[selectedMetric].definition}
          </p>
          <div className="mt-5 rounded-lg border border-grey-200 bg-grey-50 p-4">
            <p className="text-xs uppercase text-grey-500">Source model</p>
            <p className="mt-2 font-mono text-sm">{metricSources[selectedMetric].table}</p>
          </div>
          <button
            className="mt-4 rounded-lg border border-grey-300 px-3 py-2 text-sm transition hover:border-ink active:translate-y-px"
            onClick={() => setActiveView("lineage")}
            type="button"
          >
            Open full lineage
          </button>
        </Panel>
      </section>

      <section className="grid gap-5 xl:grid-cols-[1fr_1fr]">
        <div className="grid gap-3 md:grid-cols-2">
          {insights.map((insight) => (
            <InsightCard insight={insight} key={insight.label} />
          ))}
        </div>

        <Panel>
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-sm text-grey-500">Accounts to watch</p>
              <h2 className="mt-1 text-xl font-semibold">Risk is concentrated in a few logos.</h2>
            </div>
            <button
              className="rounded-lg border border-grey-300 px-3 py-2 text-sm transition hover:border-ink active:translate-y-px"
              onClick={() => setActiveView("at-risk")}
              type="button"
            >
              Open list
            </button>
          </div>
          <div className="mt-4 divide-y divide-grey-200">
            {topRisk.map((account) => (
              <button
                className="grid w-full grid-cols-[1fr_auto] gap-3 py-3 text-left transition hover:text-amber-ink"
                key={account.customer_id}
                onClick={() => {
                  setSelectedAccount(account);
                  setActiveView("at-risk");
                }}
                type="button"
              >
                <span>
                  <span className="block font-medium">{account.company}</span>
                  <span className="block font-mono text-xs text-grey-500">
                    {account.reason_codes.join(" / ")}
                  </span>
                </span>
                <span className="font-mono text-sm">{account.risk_score}</span>
              </button>
            ))}
          </div>
        </Panel>
      </section>
    </div>
  );
}

function MovementView({
  months,
  range,
  totals,
}: {
  months: MovementMonth[];
  range: RangeOption;
  totals: ReturnType<typeof movementTotals>;
}) {
  const latest = months.at(-1);

  return (
    <div className="space-y-5">
      <section className="grid gap-5 xl:grid-cols-[0.9fr_1.1fr]">
        <Panel>
          <p className="text-sm text-grey-500">Movement window</p>
          <h2 className="mt-1 text-2xl font-semibold">{range} month MRR waterfall</h2>
          <div className="mt-6 grid grid-cols-2 gap-3">
            <MovementStat label="New" value={totals.new} />
            <MovementStat label="Expansion" value={totals.expansion} />
            <MovementStat label="Contraction" value={totals.contraction} warn />
            <MovementStat label="Churn" value={totals.churn} warn />
            <MovementStat label="Reactivation" value={totals.reactivation} />
            <MovementStat label="Net" value={totals.net} />
          </div>
          {latest ? (
            <p className="mt-5 text-sm leading-6 text-grey-600">
              {monthName(latest.month)} ended at {money(latest.ending_mrr)} after{" "}
              {signedMoney(latest.net_new_mrr)} net movement.
            </p>
          ) : null}
        </Panel>

        <Panel>
          <p className="text-sm text-grey-500">Component bridge</p>
          <h2 className="mt-1 text-xl font-semibold">Revenue gained and lost by source.</h2>
          <Waterfall totals={totals} />
        </Panel>
      </section>

      <Panel>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-sm text-grey-500">Monthly ledger</p>
            <h2 className="mt-1 text-xl font-semibold">Movement reconciles back to ending MRR.</h2>
          </div>
          <p className="font-mono text-sm text-grey-500">{months.length} months</p>
        </div>
        <MovementTable months={months} />
      </Panel>
    </div>
  );
}

function CohortsView({
  cohorts,
  selectedCohort,
  selectedDetail,
  setSelectedCohort,
}: {
  cohorts: Cohort[];
  selectedCohort: { cohort: Cohort; ageMonth: number } | null;
  selectedDetail: ReturnType<typeof cohortCellDetail> | null;
  setSelectedCohort: (value: { cohort: Cohort; ageMonth: number }) => void;
}) {
  return (
    <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_300px]">
      <Panel>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-sm text-grey-500">Retention heatmap</p>
            <h2 className="mt-1 text-xl font-semibold">Cohorts decay at different speeds.</h2>
          </div>
          <p className="text-sm text-grey-500">Trailing logo retention</p>
        </div>
        <div className="mt-6 overflow-x-auto">
          <div className="min-w-[740px]">
            <div className="grid grid-cols-[104px_repeat(12,minmax(38px,1fr))] gap-2 font-mono text-xs text-grey-500">
              <span>Cohort</span>
              {Array.from({ length: 12 }, (_, index) => (
                <span className="text-center" key={index}>
                  M{index}
                </span>
              ))}
            </div>
            <div className="mt-3 space-y-2">
              {cohorts.map((cohort) => (
                <div
                  className="grid grid-cols-[104px_repeat(12,minmax(38px,1fr))] gap-2"
                  key={cohort.cohort}
                >
                  <div className="text-sm text-grey-600">
                    {monthName(cohort.cohort)}
                    <span className="block font-mono text-xs text-grey-400">
                      {cohort.customers} logos
                    </span>
                  </div>
                  {Array.from({ length: 12 }, (_, index) => {
                    const value = cohort.values.find((item) => item.age_month === index);
                    const selected =
                      selectedCohort?.cohort.cohort === cohort.cohort &&
                      selectedCohort.ageMonth === index;

                    return (
                      <button
                        className={[
                          "h-9 rounded-md border text-[11px] font-medium transition active:translate-y-px",
                          selected ? "border-ink" : "border-transparent hover:border-grey-400",
                        ].join(" ")}
                        key={index}
                        onClick={() => setSelectedCohort({ cohort, ageMonth: index })}
                        style={{ backgroundColor: cohortHeat(value?.retention_pct) }}
                        type="button"
                      >
                        {value ? `${Math.round(value.retention_pct * 100)}%` : ""}
                      </button>
                    );
                  })}
                </div>
              ))}
            </div>
          </div>
        </div>
      </Panel>

      <Panel>
        <p className="text-sm text-grey-500">Selected cohort</p>
        {selectedDetail ? (
          <>
            <h2 className="mt-1 text-2xl font-semibold">{monthName(selectedDetail.cohort)}</h2>
            <div className="mt-5 grid gap-3">
              <DetailStat label="Age" value={`M${selectedDetail.ageMonth}`} />
              <DetailStat label="Retention" value={percent(selectedDetail.retentionPct)} />
              <DetailStat label="Retained logos" value={`${selectedDetail.retainedCustomers}`} />
            </div>
            <p className="mt-5 text-sm leading-6 text-grey-600">
              Retention is counted from active customer-month MRR in the selected cohort.
            </p>
          </>
        ) : (
          <p className="mt-4 text-sm text-grey-600">No cohort cell selected.</p>
        )}
      </Panel>
    </div>
  );
}

function RiskView({
  accounts,
  riskFilter,
  selectedAccount,
  setRiskFilter,
  setSelectedAccount,
}: {
  accounts: Account[];
  riskFilter: RiskFilter;
  selectedAccount: Account | null;
  setRiskFilter: (filter: RiskFilter) => void;
  setSelectedAccount: (account: Account) => void;
}) {
  const focus = selectedAccount ? accountFocus(selectedAccount) : null;

  return (
    <div className="grid gap-5 xl:grid-cols-[1fr_360px]">
      <Panel>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-sm text-grey-500">At-risk accounts</p>
            <h2 className="mt-1 text-xl font-semibold">Ranked by invoice and revenue signals.</h2>
          </div>
          <div className="flex gap-2">
            {(["all", "high", "medium"] as RiskFilter[]).map((filter) => (
              <button
                className={[
                  "rounded-lg border px-3 py-2 text-sm transition active:translate-y-px",
                  riskFilter === filter
                    ? "border-ink bg-ink text-paper"
                    : "border-grey-300 hover:border-ink",
                ].join(" ")}
                key={filter}
                onClick={() => setRiskFilter(filter)}
                type="button"
              >
                {filter}
              </button>
            ))}
          </div>
        </div>
        <div className="mt-5 divide-y divide-grey-200">
          {accounts.map((account) => (
            <button
              className={[
                "grid w-full gap-3 py-4 text-left transition hover:text-amber-ink",
                "md:grid-cols-[1fr_120px_120px_1.2fr]",
              ].join(" ")}
              key={account.customer_id}
              onClick={() => setSelectedAccount(account)}
              type="button"
            >
              <span>
                <span className="block font-medium">{account.company}</span>
                <span className="block font-mono text-xs text-grey-500">
                  {account.customer_id}
                </span>
              </span>
              <MetricLine label="MRR" value={money(account.mrr)} />
              <MetricLine label="Risk" value={`${account.risk_score}`} tone={account.risk_band} />
              <span className="flex flex-wrap gap-2">
                {account.reason_codes.map((reason) => (
                  <span
                    className="rounded-full border border-amber px-2 py-1 text-xs text-amber-ink"
                    key={reason}
                  >
                    {reason}
                  </span>
                ))}
              </span>
            </button>
          ))}
        </div>
      </Panel>

      <Panel>
        <p className="text-sm text-grey-500">Account drawer</p>
        {focus && selectedAccount ? (
          <>
            <h2 className="mt-1 text-2xl font-semibold">{focus.company}</h2>
            <p className="mt-3 text-sm leading-6 text-grey-600">{focus.headline}</p>
            <div className="mt-5 grid gap-3">
              <DetailStat label="MRR" value={money(selectedAccount.mrr)} />
              <DetailStat label="Risk band" value={selectedAccount.risk_band} />
              <DetailStat label="Invoice" value={selectedAccount.last_invoice_status} />
            </div>
            <div className="mt-5 rounded-lg border border-grey-200 bg-grey-50 p-4">
              <p className="text-xs uppercase text-grey-500">Why flagged</p>
              <p className="mt-2 text-sm leading-6">{focus.reasonText}</p>
              <p className="mt-3 text-sm text-grey-600">{focus.statusText}</p>
            </div>
          </>
        ) : (
          <p className="mt-4 text-sm text-grey-600">No account selected.</p>
        )}
      </Panel>
    </div>
  );
}

function LineageView({
  metrics,
  selectedMetric,
}: {
  metrics: DemoMetrics;
  selectedMetric: MetricKey;
}) {
  return (
    <div className="space-y-5">
      <section className="grid gap-5 xl:grid-cols-[0.8fr_1.2fr]">
        <Panel>
          <p className="text-sm text-grey-500">Selected metric</p>
          <h2 className="mt-1 text-2xl font-semibold">{selectedMetric}</h2>
          <p className="mt-4 text-sm leading-6 text-grey-600">
            {metricSources[selectedMetric].definition}
          </p>
          <div className="mt-5 rounded-lg bg-ink p-4 text-paper">
            <p className="text-xs uppercase text-grey-300">Primary model</p>
            <p className="mt-2 font-mono text-sm">{metricSources[selectedMetric].table}</p>
          </div>
        </Panel>
        <Panel>
          <p className="text-sm text-grey-500">Warehouse shape</p>
          <h2 className="mt-1 text-xl font-semibold">Raw Stripe rows become dbt marts.</h2>
          <div className="mt-5 grid gap-3 sm:grid-cols-2">
            {metrics.lineage.tables.map((table) => (
              <div className="rounded-lg border border-grey-200 bg-grey-50 p-4" key={table.name}>
                <p className="font-mono text-xs text-grey-500">{table.name}</p>
                <p className="mt-2 font-mono text-2xl">{table.rows.toLocaleString()}</p>
              </div>
            ))}
          </div>
        </Panel>
      </section>

      <Panel>
        <p className="text-sm text-grey-500">Metric contract</p>
        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {metrics.lineage.metric_definitions.map((item) => (
            <div className="rounded-lg border border-grey-200 p-4" key={item.metric}>
              <p className="font-mono text-sm text-signal-ink">{item.metric}</p>
              <p className="mt-2 text-sm leading-6 text-grey-600">{item.definition}</p>
            </div>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return <div className="rounded-xl border border-grey-200 bg-paper p-5">{children}</div>;
}

function StatusPill({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-grey-800 bg-grey-900 p-3">
      <p className="text-xs text-grey-400">{label}</p>
      <p className="mt-1 font-mono text-sm text-paper">{value}</p>
    </div>
  );
}

function SegmentedControl({
  label,
  options,
  selected,
  onSelect,
}: {
  label: string;
  options: RangeOption[];
  selected: RangeOption;
  onSelect: (value: RangeOption) => void;
}) {
  return (
    <div className="flex items-center gap-2 rounded-lg border border-grey-200 bg-grey-50 p-1">
      <span className="px-2 text-xs text-grey-500">{label}</span>
      {options.map((option) => (
        <button
          className={[
            "rounded-md px-3 py-1.5 font-mono text-sm transition active:translate-y-px",
            selected === option ? "bg-ink text-paper" : "text-grey-600 hover:text-ink",
          ].join(" ")}
          key={option}
          onClick={() => onSelect(option)}
          type="button"
        >
          {option}m
        </button>
      ))}
    </div>
  );
}

function MetricCard({
  label,
  value,
  detail,
  tone,
  selected,
  onClick,
}: {
  label: MetricKey;
  value: string;
  detail: string;
  tone: "good" | "warn" | "neutral";
  selected: boolean;
  onClick: () => void;
}) {
  return (
    <button
      className={[
        "rounded-xl border bg-paper p-4 text-left transition active:translate-y-px",
        selected ? "border-ink shadow-[0_12px_30px_rgba(11,11,12,0.08)]" : "border-grey-200",
      ].join(" ")}
      onClick={onClick}
      type="button"
    >
      <span className="text-xs uppercase text-grey-500">{label}</span>
      <span className={`mt-3 block font-mono text-3xl ${toneClass(tone)}`}>{value}</span>
      <span className="mt-3 block text-sm text-grey-600">{detail}</span>
    </button>
  );
}

function InsightCard({ insight }: { insight: ReturnType<typeof dashboardInsights>[number] }) {
  return (
    <div className="rounded-xl border border-grey-200 bg-paper p-4">
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm text-grey-500">{insight.label}</p>
        <p className={`font-mono text-sm ${toneClass(insight.tone)}`}>{insight.value}</p>
      </div>
      <p className="mt-3 text-sm leading-6 text-grey-600">{insight.detail}</p>
    </div>
  );
}

function TrendChart({ months }: { months: MovementMonth[] }) {
  if (months.length === 0) {
    return <div className="mt-6 h-72 rounded-lg border border-dashed border-grey-200" />;
  }

  const values = months.map((point) => point.ending_mrr);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = Math.max(1, max - min);
  const midpoint = min + range / 2;

  return (
    <div className="mt-6 grid gap-3 sm:grid-cols-[68px_1fr]">
      <div className="hidden h-72 flex-col justify-between py-1 text-right font-mono text-[10px] text-grey-500 sm:flex">
        <span>{compactMoney(max)}</span>
        <span>{compactMoney(midpoint)}</span>
        <span>{compactMoney(min)}</span>
      </div>
      <div className="relative h-72 overflow-hidden border-b border-grey-200">
        <div className="absolute inset-x-0 top-1/3 border-t border-grey-100" />
        <div className="absolute inset-x-0 top-2/3 border-t border-grey-100" />
        <div
          className="relative grid h-full items-end gap-2"
          style={{ gridTemplateColumns: `repeat(${months.length}, minmax(38px, 1fr))` }}
        >
          {months.map((point) => {
            const height = 20 + ((point.ending_mrr - min) / range) * 72;
            const positive = point.net_new_mrr >= 0;

            return (
              <div className="grid h-full grid-rows-[18px_1fr_22px] gap-1" key={point.month}>
                <span className="text-center font-mono text-[10px] text-grey-500">
                  {months.length <= 6 ? compactMoney(point.ending_mrr) : ""}
                </span>
                <div className="flex min-h-0 items-end">
                  <div
                    className={[
                      "mx-auto w-full max-w-20 rounded-t-md shadow-[inset_0_1px_0_rgba(251,251,246,0.18)] transition hover:opacity-85",
                      positive ? "bg-ink" : "bg-amber",
                    ].join(" ")}
                    style={{ height: `${height}%` }}
                    title={`${monthName(point.month)} ${money(point.ending_mrr)}`}
                  />
                </div>
                <span className="pb-2 text-center font-mono text-[10px] text-grey-500">
                  {monthName(point.month).slice(0, 3)}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function Waterfall({ totals }: { totals: ReturnType<typeof movementTotals> }) {
  const items = [
    { label: "New", value: totals.new, tone: "good" as const },
    { label: "Expansion", value: totals.expansion, tone: "good" as const },
    { label: "Contraction", value: totals.contraction, tone: "warn" as const },
    { label: "Churn", value: totals.churn, tone: "warn" as const },
    { label: "Reactivation", value: totals.reactivation, tone: "good" as const },
  ];
  const max = Math.max(...items.map((item) => Math.abs(item.value)), 1);

  return (
    <div className="mt-8 space-y-4">
      {items.map((item) => (
        <div className="grid grid-cols-[120px_1fr_92px] items-center gap-3" key={item.label}>
          <p className="text-sm text-grey-600">{item.label}</p>
          <div className="h-8 rounded-lg bg-grey-50">
            <div
              className={`h-8 rounded-lg ${item.tone === "good" ? "bg-signal" : "bg-amber"}`}
              style={{ width: `${Math.max(6, (Math.abs(item.value) / max) * 100)}%` }}
            />
          </div>
          <p className={`text-right font-mono text-sm ${toneClass(item.tone)}`}>
            {signedMoney(item.value)}
          </p>
        </div>
      ))}
    </div>
  );
}

function MovementTable({ months }: { months: MovementMonth[] }) {
  return (
    <div className="mt-5 overflow-x-auto">
      <table className="w-full min-w-[840px] border-collapse text-left text-sm">
        <thead className="border-b border-grey-200 text-xs uppercase text-grey-500">
          <tr>
            {["Month", "Start", "New", "Expansion", "Contraction", "Churn", "End"].map((head) => (
              <th className="py-3 pr-4 font-medium" key={head}>
                {head}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {months.map((month) => (
            <tr className="border-b border-grey-100 last:border-b-0" key={month.month}>
              <td className="py-3 pr-4 font-mono">{monthName(month.month)}</td>
              <td className="py-3 pr-4 font-mono">{money(month.starting_mrr)}</td>
              <td className="py-3 pr-4 font-mono text-signal-ink">{signedMoney(month.new)}</td>
              <td className="py-3 pr-4 font-mono text-signal-ink">
                {signedMoney(month.expansion)}
              </td>
              <td className="py-3 pr-4 font-mono text-amber-ink">
                {signedMoney(month.contraction)}
              </td>
              <td className="py-3 pr-4 font-mono text-amber-ink">{signedMoney(month.churn)}</td>
              <td className="py-3 pr-4 font-mono">{money(month.ending_mrr)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function MovementStat({
  label,
  value,
  warn,
}: {
  label: string;
  value: number;
  warn?: boolean;
}) {
  return (
    <div className="rounded-lg border border-grey-200 bg-grey-50 p-4">
      <p className="text-xs uppercase text-grey-500">{label}</p>
      <p className={`mt-2 font-mono text-xl ${warn ? "text-amber-ink" : "text-signal-ink"}`}>
        {signedMoney(value)}
      </p>
    </div>
  );
}

function DetailStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-grey-200 bg-grey-50 p-4">
      <p className="text-xs uppercase text-grey-500">{label}</p>
      <p className="mt-2 font-mono text-xl">{value}</p>
    </div>
  );
}

function MetricLine({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone?: "high" | "medium" | "low";
}) {
  const color = tone === "high" || tone === "medium" ? "text-amber-ink" : "text-ink";
  return (
    <span>
      <span className="block text-xs uppercase text-grey-500">{label}</span>
      <span className={`mt-1 block font-mono text-lg ${color}`}>{value}</span>
    </span>
  );
}

function cohortHeat(value = 0) {
  if (value === 0) {
    return "rgba(233, 233, 228, 0.7)";
  }

  const alpha = 0.18 + value * 0.72;
  return `rgba(22, 193, 114, ${alpha})`;
}

function compactMoney(value: number) {
  return new Intl.NumberFormat("en-US", {
    currency: "USD",
    maximumFractionDigits: 0,
    notation: "compact",
    style: "currency",
  }).format(value);
}

function toneClass(tone: "good" | "warn" | "neutral") {
  if (tone === "good") {
    return "text-signal-ink";
  }
  if (tone === "warn") {
    return "text-amber-ink";
  }
  return "text-ink";
}
