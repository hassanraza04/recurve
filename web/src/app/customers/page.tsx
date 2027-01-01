import type { Metadata } from "next";

import { getAccount, getCustomers } from "@/lib/data";

import { Customers } from "./customers";

export const metadata: Metadata = { title: "Customers" };

export default async function Page() {
  const [account, customers] = await Promise.all([getAccount(), getCustomers()]);
  return <Customers currency={account.currency} customers={customers} />;
}
