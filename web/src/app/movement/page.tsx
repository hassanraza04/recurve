import type { Metadata } from "next";

import { getAccount, getRevenue } from "@/lib/data";

import { Movement } from "./movement";

export const metadata: Metadata = { title: "Movement" };

export default async function Page() {
  const [account, months] = await Promise.all([getAccount(), getRevenue()]);
  return <Movement currency={account.currency} months={months} />;
}
