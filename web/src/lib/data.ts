import "server-only";

import demo from "@/data/demo.json";

import type { Account, Cohort, Customer, Month, Source } from "./types";

const sections = {
  account: demo.account as Account,
  revenue: demo.revenue as Month[],
  cohorts: demo.cohorts as Cohort[],
  customers: demo.customers as unknown as Customer[],
  sources: demo.sources as Source[],
};

/**
 * Reads from the API when RECURVE_API_URL is set, and from the bundled demo
 * otherwise. A failing API is an error. It never falls back to demo numbers.
 */
async function load<K extends keyof typeof sections>(name: K): Promise<(typeof sections)[K]> {
  const api = process.env.RECURVE_API_URL;
  if (!api) return sections[name];

  const account = process.env.RECURVE_ACCOUNT ?? "stripe";
  const path = name === "account" ? "" : `/${name}`;
  const response = await fetch(`${api}/v1/accounts/${account}${path}`, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`The API answered ${response.status} for ${name} of account ${account}.`);
  }
  return response.json();
}

export const getAccount = () => load("account");
export const getRevenue = () => load("revenue");
export const getCohorts = () => load("cohorts");
export const getCustomers = () => load("customers");
export const getSources = () => load("sources");
