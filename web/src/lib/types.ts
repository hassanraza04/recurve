export type Account = {
  id: string;
  name: string;
  source: "demo" | "stripe_test";
  currency: string;
  as_of: string;
};

export type Month = {
  month: string;
  starting_mrr: number;
  new_mrr: number;
  expansion_mrr: number;
  reactivation_mrr: number;
  contraction_mrr: number;
  churned_mrr: number;
  ending_mrr: number;
  starting_customers: number;
  new_customers: number;
  reactivated_customers: number;
  churned_customers: number;
  ending_customers: number;
  net_revenue_retention: number | null;
  gross_revenue_retention: number | null;
  customer_churn_rate: number | null;
};

export type CohortAge = {
  months_since_start: number;
  customers: number;
  mrr: number;
  customer_retention: number;
  revenue_retention: number;
};

export type Cohort = { month: string; ages: CohortAge[] };

export type RiskBand = "high" | "medium" | "low" | "none" | "churned";

export type RiskSignal = {
  signal: "cancelling" | "unpaid_invoice" | "downgraded" | "late_payments";
  points: number;
  at: string;
};

export type Customer = {
  id: string;
  name: string;
  country: string | null;
  plan: string;
  billing_interval: string;
  first_month: string;
  mrr: number;
  risk_score: number;
  risk_band: RiskBand;
  mrr_history: number[];
  risk_signals: RiskSignal[];
  invoices: { date: string; status: "paid" | "open" | "uncollectible"; amount: number }[];
};

export type Source = { layer: "raw" | "marts"; name: string; rows: number };
