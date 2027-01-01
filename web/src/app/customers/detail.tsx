import { Trend } from "@/components/trend";
import { day, money, monthLong } from "@/lib/format";
import { explainSignal } from "@/lib/revenue";
import type { Customer } from "@/lib/types";

const bands = {
  high: "High risk",
  medium: "Medium risk",
  low: "Low risk",
  none: "No warning signs",
  churned: "No longer a customer",
};

const statuses = { paid: "Paid", open: "Unpaid", uncollectible: "Never paid" };

export function Detail({
  customer,
  currency,
  onBack,
}: {
  customer: Customer;
  currency: string;
  onBack: () => void;
}) {
  const start = new Date(customer.first_month);
  const points = customer.mrr_history.map((value, index) => ({
    month: new Date(Date.UTC(start.getUTCFullYear(), start.getUTCMonth() + index)).toISOString(),
    value,
  }));

  return (
    <>
      <button className="back" onClick={onBack} type="button">
        All customers
      </button>
      <div className="page-head">
        <h1>{customer.name}</h1>
      </div>
      <p className="summary">
        {customer.risk_band === "churned"
          ? `Was on ${customer.plan}, billed every ${customer.billing_interval}. First paid in ${monthLong(customer.first_month)}.`
          : `Pays ${money(customer.mrr, currency)} a month on ${customer.plan}, billed every ${customer.billing_interval}. Customer since ${monthLong(customer.first_month)}.`}
      </p>

      <section>
        <h2>MRR since the first payment</h2>
        <Trend currency={currency} label={`MRR for ${customer.name}`} points={points} small />
      </section>

      <div className="columns">
        <section>
          <h2>
            {bands[customer.risk_band]}
            {customer.risk_score ? `, ${customer.risk_score} of 100` : ""}
          </h2>
          {customer.risk_signals.length ? (
            <table className="ledger">
              <tbody>
                {customer.risk_signals.map((signal) => (
                  <tr key={signal.signal}>
                    <th scope="row">{explainSignal(signal)}</th>
                    <td>{signal.points} points</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p>
              {customer.risk_band === "churned"
                ? "Risk is only scored for paying customers."
                : "No cancellation, unpaid invoice, downgrade or late payment on record."}
            </p>
          )}
        </section>
        <section>
          <h2>Latest invoices</h2>
          <table className="ledger">
            <tbody>
              {customer.invoices.map((invoice, index) => (
                <tr key={index}>
                  <th scope="row">
                    {day(invoice.date)}
                    <small data-bad={invoice.status !== "paid" || undefined}>
                      {statuses[invoice.status]}
                    </small>
                  </th>
                  <td>{money(invoice.amount, currency)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </div>
    </>
  );
}
