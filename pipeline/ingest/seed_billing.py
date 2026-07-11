"""Generate and export Recurve's deterministic demo billing data.

The public demo is built from safe synthetic data. It still uses Stripe-shaped
tables so the local warehouse path proves the same analytics contract that a
future Stripe ingest path will use.
"""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

DEMO_TENANT_ID = "demo"
SECONDARY_TENANT_ID = "benchmark"
DEMO_TENANT_SLUG = "demo"
AS_OF_MONTH = date(2026, 6, 1)

PLAN_CATALOG = [
    {"tier": "starter", "unit_amount": 4900, "interval": "month"},
    {"tier": "growth", "unit_amount": 14900, "interval": "month"},
    {"tier": "scale", "unit_amount": 49900, "interval": "month"},
]

DEMO_CONFIG = {
    "months_of_history": 30,
    "starting_customers": 40,
    "monthly_signups": (8, 22),
    "plans": PLAN_CATALOG,
}

COUNTRIES = ["US", "CA", "GB", "DE", "AU", "NL", "FR"]
COMPANY_WORDS = [
    "Atlas",
    "Northstar",
    "Ledger",
    "Pioneer",
    "Signal",
    "Summit",
    "Vector",
    "Harbor",
    "Beacon",
    "Craft",
]


@dataclass(frozen=True)
class CustomerPlan:
    tenant_id: str
    customer_id: str
    company: str
    signup_month: date
    initial_price_id: str
    quantity: int
    upgrade_month: date | None
    downgrade_month: date | None
    churn_month: date | None
    reactivation_month: date | None


def add_months(value: date, months: int) -> date:
    month = value.month - 1 + months
    year = value.year + month // 12
    month = month % 12 + 1
    return date(year, month, 1)


def month_range(months_of_history: int = 30) -> list[date]:
    first = add_months(AS_OF_MONTH, -(months_of_history - 1))
    return [add_months(first, offset) for offset in range(months_of_history)]


def build_demo_dataset() -> dict[str, list[dict[str, Any]]]:
    """Return deterministic Stripe-shaped raw tables for demo and isolation tenants."""

    months = month_range(int(DEMO_CONFIG["months_of_history"]))
    dataset = {
        "customers": [],
        "subscriptions": [],
        "subscription_items": [],
        "invoices": [],
        "prices": [],
    }

    _append_tenant(dataset, DEMO_TENANT_ID, months, seed=1701, scale=1.0)
    _append_tenant(dataset, SECONDARY_TENANT_ID, months, seed=2903, scale=0.38)

    for rows in dataset.values():
        rows.sort(key=lambda row: tuple(str(value) for value in row.values()))

    return dataset


def write_demo_duckdb(path: str) -> None:
    """Write raw demo tables into a DuckDB warehouse at ``path``."""

    try:
        import duckdb
    except ModuleNotFoundError as exc:  # pragma: no cover - depends on local setup
        raise RuntimeError("DuckDB is required to write the local warehouse.") from exc

    dataset = build_demo_dataset()
    warehouse_path = Path(path)
    warehouse_path.parent.mkdir(parents=True, exist_ok=True)

    with duckdb.connect(str(warehouse_path)) as conn:
        conn.execute("create schema if not exists raw")
        for table_name, rows in dataset.items():
            conn.execute(f"drop table if exists raw.{table_name}")
            if not rows:
                continue
            columns = list(rows[0].keys())
            column_sql = ", ".join(f"{column} varchar" for column in columns)
            conn.execute(f"create table raw.{table_name} ({column_sql})")
            placeholders = ", ".join("?" for _ in columns)
            values = [[_stringify(row[column]) for column in columns] for row in rows]
            conn.executemany(
                f"insert into raw.{table_name} ({', '.join(columns)}) values ({placeholders})",
                values,
            )


def export_demo_json(path: str) -> None:
    """Export static metrics JSON for the hosted read-only backend."""

    from pipeline.ingest.demo_metrics import build_demo_metrics

    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(build_demo_metrics(build_demo_dataset()), indent=2, sort_keys=True),
        encoding="utf-8",
    )


def seed_demo_tenant() -> None:
    write_demo_duckdb("data/local/recurve.duckdb")


def _append_tenant(
    dataset: dict[str, list[dict[str, Any]]],
    tenant_id: str,
    months: list[date],
    seed: int,
    scale: float,
) -> None:
    rng = random.Random(seed)
    price_ids = _append_prices(dataset, tenant_id, months[0])
    customers = _build_customer_plans(tenant_id, months, rng, price_ids, scale)

    for customer in customers:
        dataset["customers"].append(_customer_row(customer, rng))
        periods = _subscription_periods(customer, price_ids)
        _append_subscription_rows(dataset, customer, periods)
        _append_invoice_rows(dataset, customer, periods, months, rng)


def _append_prices(
    dataset: dict[str, list[dict[str, Any]]],
    tenant_id: str,
    created_month: date,
) -> dict[str, str]:
    price_ids = {}
    for plan in PLAN_CATALOG:
        price_id = f"price_{tenant_id}_{plan['tier']}"
        price_ids[str(plan["tier"])] = price_id
        dataset["prices"].append(
            {
                "tenant_id": tenant_id,
                "id": price_id,
                "nickname": str(plan["tier"]).title(),
                "product": "Recurve Demo Subscription",
                "tier": plan["tier"],
                "unit_amount": plan["unit_amount"],
                "currency": "usd",
                "recurring_interval": plan["interval"],
                "created": created_month.isoformat(),
            }
        )
    return price_ids


def _build_customer_plans(
    tenant_id: str,
    months: list[date],
    rng: random.Random,
    price_ids: dict[str, str],
    scale: float,
) -> list[CustomerPlan]:
    customers: list[CustomerPlan] = []
    customer_number = 0
    starting_customers = max(8, int(int(DEMO_CONFIG["starting_customers"]) * scale))

    for _ in range(starting_customers):
        customer_number += 1
        customers.append(
            _customer_plan(tenant_id, customer_number, months[0], months, rng, price_ids)
        )

    low, high = DEMO_CONFIG["monthly_signups"]
    for month_index, signup_month in enumerate(months[1:], start=1):
        seasonal = 1.0 + (0.25 if signup_month.month in {1, 9, 10} else 0)
        new_count = max(1, int(rng.randint(int(low), int(high)) * scale * seasonal))
        if month_index % 6 == 0:
            new_count += max(1, int(4 * scale))
        for _ in range(new_count):
            customer_number += 1
            customers.append(
                _customer_plan(tenant_id, customer_number, signup_month, months, rng, price_ids)
            )

    return customers


def _customer_plan(
    tenant_id: str,
    customer_number: int,
    signup_month: date,
    months: list[date],
    rng: random.Random,
    price_ids: dict[str, str],
) -> CustomerPlan:
    company = f"{rng.choice(COMPANY_WORDS)} {customer_number:03d}"
    initial_tier = rng.choices(["starter", "growth", "scale"], weights=[62, 30, 8], k=1)[0]
    signup_index = months.index(signup_month)
    remaining = len(months) - signup_index - 1

    current_upgrade = remaining >= 1 and customer_number % 31 == 0
    current_downgrade = remaining >= 1 and customer_number % 37 == 0
    current_churn = remaining >= 1 and customer_number % 47 == 0
    current_reactivation = remaining >= 5 and customer_number % 53 == 0
    early_churn = remaining >= 3 and customer_number % 9 == 0

    if current_upgrade:
        initial_tier = "growth"
    if current_downgrade and initial_tier == "starter":
        initial_tier = "growth"

    upgrade_month = (
        add_months(signup_month, rng.randint(4, 9))
        if remaining > 9 and customer_number % 5 == 0
        else None
    )
    downgrade_month = (
        add_months(signup_month, rng.randint(7, 13))
        if remaining > 13 and customer_number % 11 == 0
        else None
    )
    churn_month = (
        add_months(signup_month, rng.randint(9, 18))
        if remaining > 18 and customer_number % 7 == 0
        else None
    )
    reactivation_month = (
        add_months(churn_month, 3) if churn_month and customer_number % 14 == 0 else None
    )

    if current_reactivation:
        upgrade_month = None
        downgrade_month = None
        churn_month = add_months(AS_OF_MONTH, -3)
        reactivation_month = AS_OF_MONTH
    elif current_churn:
        downgrade_month = None
        churn_month = AS_OF_MONTH
        reactivation_month = None
    elif current_downgrade:
        upgrade_month = None
        downgrade_month = AS_OF_MONTH
        churn_month = None
        reactivation_month = None
    elif current_upgrade:
        upgrade_month = AS_OF_MONTH
        downgrade_month = None
        churn_month = None
        reactivation_month = None
    elif early_churn:
        churn_offset = rng.randint(2, min(5, remaining))
        churn_month = add_months(signup_month, churn_offset)
        reactivation_month = None

    return CustomerPlan(
        tenant_id=tenant_id,
        customer_id=f"cus_{tenant_id}_{customer_number:04d}",
        company=company,
        signup_month=signup_month,
        initial_price_id=price_ids[initial_tier],
        quantity=1 + (1 if initial_tier == "scale" and customer_number % 3 == 0 else 0),
        upgrade_month=upgrade_month if upgrade_month and upgrade_month <= AS_OF_MONTH else None,
        downgrade_month=(
            downgrade_month if downgrade_month and downgrade_month <= AS_OF_MONTH else None
        ),
        churn_month=churn_month if churn_month and churn_month <= AS_OF_MONTH else None,
        reactivation_month=(
            reactivation_month if reactivation_month and reactivation_month <= AS_OF_MONTH else None
        ),
    )


def _customer_row(customer: CustomerPlan, rng: random.Random) -> dict[str, Any]:
    domain = customer.company.lower().replace(" ", "")
    return {
        "tenant_id": customer.tenant_id,
        "id": customer.customer_id,
        "email": f"billing@{domain}.example",
        "name": customer.company,
        "company": customer.company,
        "country": rng.choice(COUNTRIES),
        "created": customer.signup_month.isoformat(),
        "metadata_segment": rng.choice(["self-serve", "sales-led", "startup", "mid-market"]),
    }


def _subscription_periods(
    customer: CustomerPlan,
    price_ids: dict[str, str],
) -> list[dict[str, Any]]:
    events = [(customer.signup_month, "signup", customer.initial_price_id)]
    if customer.upgrade_month:
        events.append(
            (
                customer.upgrade_month,
                "upgrade",
                _next_price(customer.initial_price_id, price_ids),
            )
        )
    if customer.downgrade_month:
        events.append((customer.downgrade_month, "downgrade", price_ids["starter"]))
    if customer.churn_month:
        events.append((customer.churn_month, "churn", customer.initial_price_id))
    if customer.reactivation_month:
        events.append((customer.reactivation_month, "reactivation", price_ids["growth"]))
    events.sort(key=lambda event: event[0])

    periods: list[dict[str, Any]] = []
    active_price = customer.initial_price_id
    for index, (event_month, event_name, event_price) in enumerate(events):
        if event_name == "churn":
            periods.append(
                {
                    "start": event_month,
                    "end": event_month,
                    "price_id": active_price,
                    "status": "canceled",
                    "event": "churn",
                }
            )
            active_price = event_price
            continue

        next_month = _next_event_month(events, index)
        end_month = add_months(next_month, -1) if next_month else AS_OF_MONTH
        active_price = event_price
        if end_month >= event_month:
            periods.append(
                {
                    "start": event_month,
                    "end": end_month,
                    "price_id": active_price,
                    "status": "active",
                    "event": event_name,
                }
            )

    return periods


def _next_event_month(events: list[tuple[date, str, str]], index: int) -> date | None:
    for later_month, _, _ in events[index + 1 :]:
        return later_month
    return None


def _append_subscription_rows(
    dataset: dict[str, list[dict[str, Any]]],
    customer: CustomerPlan,
    periods: list[dict[str, Any]],
) -> None:
    for index, period in enumerate(periods, start=1):
        subscription_id = f"sub_{customer.customer_id}_{index:02d}"
        item_id = f"si_{customer.customer_id}_{index:02d}"
        end_month = period["end"]
        dataset["subscriptions"].append(
            {
                "tenant_id": customer.tenant_id,
                "id": subscription_id,
                "customer_id": customer.customer_id,
                "status": period["status"],
                "price_id": period["price_id"],
                "quantity": customer.quantity,
                "start_date": period["start"].isoformat(),
                "end_date": end_month.isoformat(),
                "canceled_at": end_month.isoformat() if period["status"] == "canceled" else "",
                "current_period_start": period["start"].isoformat(),
                "current_period_end": add_months(end_month, 1).isoformat(),
                "metadata_event": period["event"],
            }
        )
        dataset["subscription_items"].append(
            {
                "tenant_id": customer.tenant_id,
                "id": item_id,
                "subscription_id": subscription_id,
                "price_id": period["price_id"],
                "quantity": customer.quantity,
                "created": period["start"].isoformat(),
            }
        )


def _append_invoice_rows(
    dataset: dict[str, list[dict[str, Any]]],
    customer: CustomerPlan,
    periods: list[dict[str, Any]],
    months: list[date],
    rng: random.Random,
) -> None:
    price_amounts = {
        f"price_{customer.tenant_id}_{plan['tier']}": int(plan["unit_amount"])
        for plan in PLAN_CATALOG
    }
    invoice_number = 0
    customer_number = int(customer.customer_id.rsplit("_", maxsplit=1)[1])
    recent_months = {AS_OF_MONTH, add_months(AS_OF_MONTH, -1)}
    recent_risk_months = {*recent_months, add_months(AS_OF_MONTH, -2)}
    for period_index, period in enumerate(periods, start=1):
        if period["status"] != "active":
            continue
        for month in months:
            if not period["start"] <= month <= period["end"]:
                continue
            invoice_number += 1
            amount = price_amounts[str(period["price_id"])] * customer.quantity
            failed = (invoice_number + len(customer.customer_id)) % 17 == 0
            if rng.random() < 0.025:
                failed = True
            if customer_number % 37 == 0 and month in recent_months:
                failed = True
            if customer_number % 31 == 0 and month in recent_risk_months:
                failed = True
            invoice_id = f"in_{customer.customer_id}_{invoice_number:03d}"
            dataset["invoices"].append(
                {
                    "tenant_id": customer.tenant_id,
                    "id": invoice_id,
                    "customer_id": customer.customer_id,
                    "subscription_id": f"sub_{customer.customer_id}_{period_index:02d}",
                    "status": "open" if failed else "paid",
                    "paid": "false" if failed else "true",
                    "amount_due": amount,
                    "amount_paid": 0 if failed else amount,
                    "currency": "usd",
                    "created": month.isoformat(),
                    "period_start": month.isoformat(),
                    "period_end": add_months(month, 1).isoformat(),
                }
            )


def _next_price(price_id: str, price_ids: dict[str, str]) -> str:
    if price_id.endswith("_starter"):
        return price_ids["growth"]
    return price_ids["scale"]


def _stringify(value: Any) -> str:
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed or export Recurve demo data.")
    parser.add_argument(
        "--warehouse",
        default="data/local/recurve.duckdb",
        help="DuckDB file to write raw demo tables into.",
    )
    parser.add_argument(
        "--export-json",
        default="",
        help="Write hosted demo metrics JSON instead of seeding DuckDB.",
    )
    args = parser.parse_args()

    if args.export_json:
        export_demo_json(args.export_json)
    else:
        write_demo_duckdb(args.warehouse)


if __name__ == "__main__":
    main()
