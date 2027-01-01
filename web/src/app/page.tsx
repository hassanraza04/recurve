import { getAccount, getCustomers, getRevenue } from "@/lib/data";
import { byRisk, isAtRisk } from "@/lib/revenue";

import { Overview } from "./overview";

export default async function Page() {
  const [account, months, customers] = await Promise.all([
    getAccount(),
    getRevenue(),
    getCustomers(),
  ]);
  const atRisk = customers.filter(isAtRisk).sort(byRisk);
  const watch = atRisk.slice(0, 5).map(({ id, name, mrr, risk_signals }) => ({
    id,
    name,
    mrr,
    risk_signals,
  }));

  return (
    <Overview
      atRiskCount={atRisk.length}
      atRiskMrr={atRisk.reduce((sum, customer) => sum + customer.mrr, 0)}
      currency={account.currency}
      months={months}
      watch={watch}
    />
  );
}
