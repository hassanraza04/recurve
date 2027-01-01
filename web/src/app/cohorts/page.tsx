import type { Metadata } from "next";

import { getAccount, getCohorts } from "@/lib/data";

import { Cohorts } from "./cohorts";

export const metadata: Metadata = { title: "Cohorts" };

export default async function Page() {
  const [account, cohorts] = await Promise.all([getAccount(), getCohorts()]);
  return <Cohorts cohorts={cohorts} currency={account.currency} />;
}
