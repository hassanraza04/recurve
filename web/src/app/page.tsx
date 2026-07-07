import type { ReactNode } from "react";

import { getDemoMetrics, type DemoMetrics, type MovementMonth } from "@/lib/metrics";

const headerShellClassName = [
  "mx-auto flex max-w-7xl flex-col gap-5 px-5 py-5 sm:px-8",
  "lg:flex-row lg:items-center lg:justify-between",
].join(" ");

export default async function Home() {
  const metrics = await getDemoMetrics();
  const current = metrics.overview.current;
  const latestMovement = metrics.movement.months.at(-1);

  return (
    <main className="min-h-dvh bg-paper text-ink">
      <header className="border-b border-grey-200">
        <div className={headerShellClassName}>
          <div className="flex items-center gap-4">
            <div className="flex h-10 w-10 items-center justify-center rounded border border-ink font-serif text-2xl">
              R
            </div>
            <div>
              <p className="font-mono text-sm font-medium uppercase text-ink">Recurve</p>
              <p className="text-sm text-grey-500">Recurring revenue command center</p>
            </div>
          </div>
          <nav className="flex flex-wrap gap-2 text-sm text-grey-600">
            {["overview", "movement", "cohorts", "at-risk", "lineage"].map((item) => (
              <a
                className="rounded border border-grey-200 px-3 py-2 hover:border-ink hover:text-ink"
                href={`#${item}`}
                key={item}
              >
                {item.replace("-", " ")}
              </a>
            ))}
          </nav>
        </div>
      </header>

      <section className="mx-auto grid max-w-7xl gap-10 px-5 py-10 sm:px-8 lg:grid-cols-[1.15fr_0.85fr] lg:py-14">
        <div>
          <p className="font-mono text-xs uppercase text-grey-500">Demo tenant</p>
          <h1 className="mt-4 max-w-4xl font-serif text-5xl leading-none text-ink sm:text-6xl">
            Know recurring revenue cold.
          </h1>
          <p className="mt-6 max-w-2xl text-lg leading-8 text-grey-600">
            A read-only SaaS analytics demo with deterministic billing data, audited revenue
            movement, cohort retention, and explainable account risk.
          </p>
        </div>
        <div className="grid grid-cols-2 gap-3 self-end">
          <Kpi label="MRR" value={money(current.mrr)} href="#lineage" />
          <Kpi label="ARR" value={money(current.arr)} href="#lineage" />
          <Kpi label="Net new" value={signedMoney(current.net_new_mrr)} tone="good" href="#lineage" />
          <Kpi label="Logo churn" value={percent(current.logo_churn_pct)} tone="warn" href="#lineage" />
        </div>
      </section>

      <section id="overview" className="border-y border-grey-200 bg-grey-50">
        <div className="mx-auto grid max-w-7xl gap-8 px-5 py-10 sm:px-8 lg:grid-cols-[0.9fr_1.1fr]">
          <div>
            <SectionLabel>Overview</SectionLabel>
            <h2 className="mt-3 font-serif text-3xl leading-tight">Revenue health</h2>
            <div className="mt-6 grid grid-cols-2 gap-3">
              <Kpi label="NRR" value={percent(current.nrr)} tone="good" href="#lineage" />
              <Kpi label="GRR" value={percent(current.grr)} href="#lineage" />
              <Kpi label="ARPA" value={money(current.arpa)} href="#lineage" />
              <Kpi label="MRR at risk" value={money(current.risk_weighted_mrr)} tone="warn" href="#lineage" />
            </div>
            <Insights metrics={metrics} />
          </div>
          <TrendChart metrics={metrics} />
        </div>
      </section>

      <section id="movement" className="mx-auto max-w-7xl px-5 py-12 sm:px-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <SectionLabel>Movement</SectionLabel>
            <h2 className="mt-3 font-serif text-3xl leading-tight">MRR waterfall</h2>
          </div>
          {latestMovement ? (
            <p className="font-mono text-sm text-grey-500">{monthName(latestMovement.month)}</p>
          ) : null}
        </div>
        <div className="mt-8 grid gap-3 md:grid-cols-5">
          <MovementKpi label="New" value={metrics.movement.latest.new} />
          <MovementKpi label="Expansion" value={metrics.movement.latest.expansion} />
          <MovementKpi label="Contraction" value={metrics.movement.latest.contraction} warn />
          <MovementKpi label="Churn" value={metrics.movement.latest.churn} warn />
          <MovementKpi label="Reactivation" value={metrics.movement.latest.reactivation} />
        </div>
        <MovementTable months={metrics.movement.months.slice(-8)} />
      </section>

      <section id="cohorts" className="border-y border-grey-200 bg-grey-50">
        <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8">
          <SectionLabel>Cohorts</SectionLabel>
          <h2 className="mt-3 font-serif text-3xl leading-tight">Retention by signup month</h2>
          <div className="mt-8 overflow-x-auto">
            <div className="min-w-[760px]">
              <div className="grid grid-cols-[120px_repeat(12,1fr)] gap-2 font-mono text-xs text-grey-500">
                <span>Cohort</span>
                {Array.from({ length: 12 }, (_, index) => (
                  <span className="text-center" key={index}>
                    M{index}
                  </span>
                ))}
              </div>
              <div className="mt-3 space-y-2">
                {metrics.cohorts.cohorts.map((cohort) => (
                  <div
                    className="grid grid-cols-[120px_repeat(12,1fr)] gap-2"
                    key={cohort.cohort}
                  >
                    <div className="font-mono text-xs text-grey-600">
                      {monthName(cohort.cohort)}
                      <span className="block text-grey-400">{cohort.customers} logos</span>
                    </div>
                    {Array.from({ length: 12 }, (_, index) => {
                      const value = cohort.values.find((item) => item.age_month === index);
                      return (
                        <div
                          className="flex h-10 items-center justify-center rounded text-xs font-medium text-ink"
                          key={index}
                          style={{
                            backgroundColor: heat(value?.retention_pct ?? 0),
                          }}
                        >
                          {value ? `${Math.round(value.retention_pct * 100)}%` : ""}
                        </div>
                      );
                    })}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="at-risk" className="mx-auto max-w-7xl px-5 py-12 sm:px-8">
        <SectionLabel>At risk</SectionLabel>
        <h2 className="mt-3 font-serif text-3xl leading-tight">Accounts to watch</h2>
        <div className="mt-8 overflow-hidden rounded border border-grey-200">
          {metrics.at_risk.accounts.map((account) => (
            <div
              className="grid gap-4 border-b border-grey-200 p-4 last:border-b-0 md:grid-cols-[1fr_120px_120px_1.4fr]"
              key={account.customer_id}
            >
              <div>
                <p className="font-medium">{account.company}</p>
                <p className="font-mono text-xs text-grey-500">{account.customer_id}</p>
              </div>
              <MetricLine label="MRR" value={money(account.mrr)} />
              <MetricLine label="Risk" value={`${account.risk_score}`} tone={account.risk_band} />
              <div className="flex flex-wrap gap-2">
                {account.reason_codes.map((reason) => (
                  <span
                    className="rounded border border-amber px-2 py-1 text-xs text-amber-ink"
                    key={reason}
                  >
                    {reason}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section id="lineage" className="border-t border-grey-200 bg-ink text-paper">
        <div className="mx-auto grid max-w-7xl gap-8 px-5 py-12 sm:px-8 lg:grid-cols-2">
          <div>
            <p className="font-mono text-xs uppercase text-grey-300">Lineage</p>
            <h2 className="mt-3 font-serif text-3xl leading-tight">Every number has a source.</h2>
            <div className="mt-6 grid grid-cols-2 gap-3">
              {metrics.lineage.tables.map((table) => (
                <div className="rounded border border-grey-700 p-4" key={table.name}>
                  <p className="font-mono text-xs text-grey-300">{table.name}</p>
                  <p className="mt-2 font-mono text-2xl">{table.rows.toLocaleString()}</p>
                </div>
              ))}
            </div>
          </div>
          <div className="space-y-3">
            {metrics.lineage.metric_definitions.map((item) => (
              <div className="rounded border border-grey-700 p-4" key={item.metric}>
                <p className="font-mono text-sm text-signal">{item.metric}</p>
                <p className="mt-2 text-sm leading-6 text-grey-200">{item.definition}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}

function Kpi({
  label,
  value,
  tone,
  href,
}: {
  label: string;
  value: string;
  tone?: "good" | "warn";
  href: string;
}) {
  const color = tone === "good" ? "text-signal-ink" : tone === "warn" ? "text-amber-ink" : "text-ink";
  return (
    <a className="rounded border border-grey-200 bg-paper p-4 hover:border-ink" href={href}>
      <span className="text-xs uppercase text-grey-500">{label}</span>
      <span className={`mt-2 block font-mono text-2xl ${color}`}>{value}</span>
    </a>
  );
}

function SectionLabel({ children }: { children: ReactNode }) {
  return <p className="font-mono text-xs uppercase text-grey-500">{children}</p>;
}

function TrendChart({ metrics }: { metrics: DemoMetrics }) {
  const values = metrics.overview.trend.map((point) => point.mrr);
  const min = Math.min(...values);
  const range = Math.max(1, Math.max(...values) - min);

  return (
    <div className="rounded border border-grey-200 bg-paper p-5">
      <div className="flex items-center justify-between">
        <p className="font-mono text-sm text-grey-500">12 month MRR</p>
        <p className="font-mono text-sm text-signal-ink">
          {signedMoney(metrics.overview.current.net_new_mrr)}
        </p>
      </div>
      <div className="mt-8 flex h-64 items-end gap-2">
        {metrics.overview.trend.map((point) => {
          const height = 18 + ((point.mrr - min) / range) * 82;

          return (
            <div className="flex h-full flex-1 flex-col items-center gap-2" key={point.month}>
              <div className="flex h-56 w-full items-end border-b border-grey-200">
                <div
                  className="w-full rounded-t bg-ink"
                  style={{ height: `${height}%` }}
                  title={`${monthName(point.month)} ${money(point.mrr)}`}
                />
              </div>
              <span className="font-mono text-[10px] text-grey-500">
                {monthName(point.month).slice(0, 3)}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function Insights({ metrics }: { metrics: DemoMetrics }) {
  const current = metrics.overview.current;
  const latest = metrics.movement.months.at(-1);
  if (!latest) {
    return null;
  }

  const lostMrr = Math.abs(latest.contraction + latest.churn);
  const insightRows = [
    {
      label: "Growth quality",
      value: `${percent(current.nrr)} NRR`,
      detail: `${money(latest.expansion)} expansion offset ${money(lostMrr)} lost MRR.`,
    },
    {
      label: "Churn pressure",
      value: percent(current.logo_churn_pct),
      detail: `${money(Math.abs(latest.churn))} churned MRR in ${monthName(latest.month)}.`,
    },
    {
      label: "Risk focus",
      value: money(current.risk_weighted_mrr),
      detail: "Failed invoices and large accounts drive the watchlist.",
    },
  ];

  return (
    <div className="mt-6 rounded border border-grey-200 bg-paper">
      {insightRows.map((row) => (
        <div className="border-b border-grey-200 p-4 last:border-b-0" key={row.label}>
          <div className="flex items-center justify-between gap-3">
            <p className="text-xs uppercase text-grey-500">{row.label}</p>
            <p className="font-mono text-sm text-ink">{row.value}</p>
          </div>
          <p className="mt-2 text-sm leading-6 text-grey-600">{row.detail}</p>
        </div>
      ))}
    </div>
  );
}

function MovementKpi({ label, value, warn }: { label: string; value: number; warn?: boolean }) {
  return (
    <div className="rounded border border-grey-200 p-4">
      <p className="text-xs uppercase text-grey-500">{label}</p>
      <p className={`mt-2 font-mono text-2xl ${warn ? "text-amber-ink" : "text-signal-ink"}`}>
        {signedMoney(value)}
      </p>
    </div>
  );
}

function MovementTable({ months }: { months: MovementMonth[] }) {
  return (
    <div className="mt-8 overflow-x-auto rounded border border-grey-200">
      <table className="w-full min-w-[820px] border-collapse text-left text-sm">
        <thead className="bg-grey-50 text-xs uppercase text-grey-500">
          <tr>
            {["Month", "Start", "New", "Expansion", "Contraction", "Churn", "End"].map((head) => (
              <th className="px-4 py-3 font-medium" key={head}>
                {head}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {months.map((month) => (
            <tr className="border-t border-grey-200" key={month.month}>
              <td className="px-4 py-3 font-mono">{monthName(month.month)}</td>
              <td className="px-4 py-3 font-mono">{money(month.starting_mrr)}</td>
              <td className="px-4 py-3 font-mono text-signal-ink">{signedMoney(month.new)}</td>
              <td className="px-4 py-3 font-mono text-signal-ink">
                {signedMoney(month.expansion)}
              </td>
              <td className="px-4 py-3 font-mono text-amber-ink">
                {signedMoney(month.contraction)}
              </td>
              <td className="px-4 py-3 font-mono text-amber-ink">{signedMoney(month.churn)}</td>
              <td className="px-4 py-3 font-mono">{money(month.ending_mrr)}</td>
            </tr>
          ))}
        </tbody>
      </table>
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
  const color = tone === "high" ? "text-amber-ink" : tone === "medium" ? "text-amber-ink" : "text-ink";
  return (
    <div>
      <p className="text-xs uppercase text-grey-500">{label}</p>
      <p className={`mt-1 font-mono text-xl ${color}`}>{value}</p>
    </div>
  );
}

function money(value: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);
}

function signedMoney(value: number) {
  const formatted = money(Math.abs(value));
  return value < 0 ? `-${formatted}` : `+${formatted}`;
}

function percent(value: number) {
  return new Intl.NumberFormat("en-US", {
    style: "percent",
    maximumFractionDigits: 1,
  }).format(value);
}

function monthName(value: string) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    year: "2-digit",
    timeZone: "UTC",
  }).format(new Date(value));
}

function heat(value: number) {
  const alpha = Math.max(0.1, Math.min(0.9, value));
  return `rgba(22, 193, 114, ${alpha})`;
}
