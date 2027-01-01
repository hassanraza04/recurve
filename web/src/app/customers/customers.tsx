"use client";

import { Suspense, useState } from "react";

import { Choice } from "@/components/choice";
import { money, monthShort, plural } from "@/lib/format";
import { explainSignal, filterCustomers, type CustomerFilter } from "@/lib/revenue";
import type { Customer } from "@/lib/types";
import { useUrlState } from "@/lib/use-url-state";

import { Detail } from "./detail";

type Props = { currency: string; customers: Customer[] };

const PAGE = 50;
const filters: { value: CustomerFilter; label: string }[] = [
  { value: "paying", label: "Paying" },
  { value: "at-risk", label: "Might leave" },
  { value: "churned", label: "Former" },
];

const titles: Record<CustomerFilter, string> = {
  paying: "paying customer",
  "at-risk": "customer",
  churned: "former customer",
};

export function Customers(props: Props) {
  return (
    <Suspense fallback={<List {...props} filter="paying" search="" />}>
      <FromUrl {...props} />
    </Suspense>
  );
}

function FromUrl(props: Props) {
  const { params, set } = useUrlState();
  const filter = filters.find(({ value }) => value === params.get("show"))?.value ?? "paying";
  const selected = props.customers.find((customer) => customer.id === params.get("id"));

  if (selected) {
    return (
      <Detail
        currency={props.currency}
        customer={selected}
        onBack={() => set({ id: null }, "push")}
      />
    );
  }
  return (
    <List
      {...props}
      filter={filter}
      key={filter}
      onFilter={(next) => set({ show: next === "paying" ? null : next })}
      onOpen={(id) => {
        set({ id }, "push");
        window.scrollTo(0, 0);
      }}
      onSearch={(text) => set({ q: text || null })}
      search={params.get("q") ?? ""}
    />
  );
}

function List({
  currency,
  customers,
  filter,
  search,
  onFilter,
  onSearch,
  onOpen,
}: Props & {
  filter: CustomerFilter;
  search: string;
  onFilter?: (filter: CustomerFilter) => void;
  onSearch?: (text: string) => void;
  onOpen?: (id: string) => void;
}) {
  const [limit, setLimit] = useState(PAGE);
  const found = filterCustomers(customers, filter, search);
  const total = found.reduce((sum, customer) => sum + customer.mrr, 0);

  return (
    <>
      <div className="page-head">
        <h1>
          {plural(found.length, titles[filter])}
          {filter === "at-risk" ? " might leave" : ""}
        </h1>
        <Choice label="Which customers" onChange={onFilter} options={filters} value={filter} />
      </div>
      <section>
        <div className="section-head">
          <label className="search">
            <span>Search by name or plan</span>
            <input
              onChange={(event) => onSearch?.(event.target.value)}
              type="search"
              value={search}
            />
          </label>
          {filter === "churned" ? null : <p>{money(total, currency)} a month in total</p>}
        </div>
        {found.length ? (
          <table className="data customers">
            <thead>
              <tr>
                <th scope="col">Customer</th>
                <th scope="col">Plan</th>
                <th scope="col">Since</th>
                <th scope="col">{filter === "churned" ? "Status" : "Warning signs"}</th>
                <th scope="col">MRR</th>
              </tr>
            </thead>
            <tbody>
              {found.slice(0, limit).map((customer) => (
                <tr key={customer.id}>
                  <th scope="row">
                    <button onClick={() => onOpen?.(customer.id)} type="button">
                      {customer.name}
                    </button>
                  </th>
                  <td>
                    {customer.plan}, {customer.billing_interval === "year" ? "yearly" : "monthly"}
                  </td>
                  <td>{monthShort(customer.first_month)}</td>
                  <td>
                    {filter === "churned"
                      ? "Left"
                      : customer.risk_signals.map((signal) => (
                          <span className="reason" key={signal.signal}>
                            {explainSignal(signal)}
                          </span>
                        ))}
                  </td>
                  <td>{money(customer.mrr, currency)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="empty">No customers match. Try a shorter name, or another group.</p>
        )}
        {found.length > limit ? (
          <button className="more" onClick={() => setLimit(limit + PAGE)} type="button">
            Show {Math.min(PAGE, found.length - limit)} more
          </button>
        ) : null}
      </section>
    </>
  );
}
