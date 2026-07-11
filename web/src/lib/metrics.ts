import demoMetrics from "@/data/demo_metrics.json";

export type MetricPoint = {
  month: string;
  mrr: number;
  net_new_mrr: number;
  active_customers: number;
};

export type OverviewPayload = {
  tenant_id: string;
  as_of_month: string;
  current: {
    mrr: number;
    arr: number;
    net_new_mrr: number;
    nrr: number;
    grr: number;
    logo_churn_pct: number;
    arpa: number;
    active_customers: number;
    risk_weighted_mrr: number;
  };
  trend: MetricPoint[];
};

export type MovementMonth = {
  month: string;
  starting_mrr: number;
  new: number;
  expansion: number;
  contraction: number;
  churn: number;
  reactivation: number;
  ending_mrr: number;
  net_new_mrr: number;
};

export type MovementPayload = {
  tenant_id: string;
  months: MovementMonth[];
  latest: {
    new: number;
    expansion: number;
    contraction: number;
    churn: number;
    reactivation: number;
  };
};

export type CohortPayload = {
  tenant_id: string;
  cohorts: {
    cohort: string;
    customers: number;
    values: {
      age_month: number;
      retention_pct: number;
      retained_customers: number;
    }[];
  }[];
};

export type AtRiskPayload = {
  tenant_id: string;
  accounts: {
    customer_id: string;
    company: string;
    mrr: number;
    risk_score: number;
    risk_band: "high" | "medium" | "low";
    reason_codes: string[];
    last_invoice_status: string;
  }[];
};

export type LineagePayload = {
  tenant_id: string;
  tables: {
    name: string;
    rows: number;
  }[];
  metric_definitions: {
    metric: string;
    definition: string;
  }[];
};

export type DemoMetrics = {
  tenant_id: string;
  overview: OverviewPayload;
  movement: MovementPayload;
  cohorts: CohortPayload;
  at_risk: AtRiskPayload;
  lineage: LineagePayload;
};

const fallbackMetrics = demoMetrics as DemoMetrics;

export async function getDemoMetrics(): Promise<DemoMetrics> {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!apiUrl) {
    return fallbackMetrics;
  }

  try {
    const [overview, movement, cohorts, atRisk, lineage] = await Promise.all([
      fetchMetric<OverviewPayload>(apiUrl, "overview"),
      fetchMetric<MovementPayload>(apiUrl, "movement"),
      fetchMetric<CohortPayload>(apiUrl, "cohorts"),
      fetchMetric<AtRiskPayload>(apiUrl, "at-risk"),
      fetchMetric<LineagePayload>(apiUrl, "lineage"),
    ]);

    return {
      tenant_id: "demo",
      overview,
      movement,
      cohorts,
      at_risk: atRisk,
      lineage,
    };
  } catch {
    return fallbackMetrics;
  }
}

async function fetchMetric<T>(apiUrl: string, endpoint: string): Promise<T> {
  const response = await fetch(`${apiUrl}/v1/metrics/demo/${endpoint}`, {
    next: { revalidate: 300 },
  });
  if (!response.ok) {
    throw new Error(`Metric request failed: ${endpoint}`);
  }
  return response.json() as Promise<T>;
}
