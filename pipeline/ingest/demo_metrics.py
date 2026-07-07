"""Build static hosted-demo metrics from the synthetic raw tables."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any

from pipeline.ingest.seed_billing import AS_OF_MONTH, DEMO_TENANT_ID, add_months, month_range


def build_demo_metrics(dataset: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    tenant_id = DEMO_TENANT_ID
    months = month_range()
    prices = {
        str(row["id"]): int(row["unit_amount"]) / 100
        for row in dataset["prices"]
        if row["tenant_id"] == tenant_id
    }
    customers = {
        str(row["id"]): row for row in dataset["customers"] if row["tenant_id"] == tenant_id
    }
    customer_month_mrr = _customer_month_mrr(dataset, tenant_id, months, prices)
    movement = _movement_payload(months, customer_month_mrr)
    overview = _overview_payload(tenant_id, months, customer_month_mrr, movement)
    cohorts = _cohort_payload(tenant_id, months, customers, customer_month_mrr)
    at_risk = _risk_payload(tenant_id, dataset, customers, customer_month_mrr)
    lineage = _lineage_payload(tenant_id, dataset)
    overview["current"]["risk_weighted_mrr"] = round(
        sum(account["mrr"] * account["risk_score"] / 100 for account in at_risk["accounts"])
    )

    return {
        "tenant_id": tenant_id,
        "overview": overview,
        "movement": movement,
        "cohorts": cohorts,
        "at_risk": at_risk,
        "lineage": lineage,
    }


def _customer_month_mrr(
    dataset: dict[str, list[dict[str, Any]]],
    tenant_id: str,
    months: list[date],
    prices: dict[str, float],
) -> dict[str, dict[date, float]]:
    mrr: dict[str, dict[date, float]] = defaultdict(lambda: defaultdict(float))
    for subscription in dataset["subscriptions"]:
        if subscription["tenant_id"] != tenant_id or subscription["status"] != "active":
            continue
        start = _parse_month(str(subscription["start_date"]))
        end = _parse_month(str(subscription["end_date"]))
        price = prices[str(subscription["price_id"])] * int(subscription["quantity"])
        customer_id = str(subscription["customer_id"])
        for month in months:
            if start <= month <= end:
                mrr[customer_id][month] += price
    return mrr


def _movement_payload(
    months: list[date],
    customer_month_mrr: dict[str, dict[date, float]],
) -> dict[str, Any]:
    rows = []
    prior_active: dict[str, bool] = defaultdict(bool)
    previous_totals: dict[str, float] = defaultdict(float)

    for month in months:
        movement = {
            "month": month.isoformat(),
            "starting_mrr": round(sum(previous_totals.values())),
            "new": 0,
            "expansion": 0,
            "contraction": 0,
            "churn": 0,
            "reactivation": 0,
            "ending_mrr": 0,
            "net_new_mrr": 0,
        }
        current_totals: dict[str, float] = {}
        for customer_id, monthly_values in customer_month_mrr.items():
            current = monthly_values.get(month, 0)
            previous = previous_totals.get(customer_id, 0)
            current_totals[customer_id] = current
            delta = current - previous

            if previous == 0 and current > 0 and not prior_active[customer_id]:
                movement["new"] += delta
            elif previous == 0 and current > 0 and prior_active[customer_id]:
                movement["reactivation"] += delta
            elif current > previous:
                movement["expansion"] += delta
            elif 0 < current < previous:
                movement["contraction"] += delta
            elif current == 0 and previous > 0:
                movement["churn"] += delta

            if current > 0:
                prior_active[customer_id] = True

        movement["ending_mrr"] = round(sum(current_totals.values()))
        movement["net_new_mrr"] = round(movement["ending_mrr"] - movement["starting_mrr"])
        for key in ["new", "expansion", "contraction", "churn", "reactivation"]:
            movement[key] = round(movement[key])
        rows.append(movement)
        previous_totals = current_totals

    latest = rows[-1].copy()
    latest.pop("month")
    latest.pop("starting_mrr")
    latest.pop("ending_mrr")
    latest.pop("net_new_mrr")
    return {"tenant_id": DEMO_TENANT_ID, "months": rows, "latest": latest}


def _overview_payload(
    tenant_id: str,
    months: list[date],
    customer_month_mrr: dict[str, dict[date, float]],
    movement: dict[str, Any],
) -> dict[str, Any]:
    trend = []
    previous_month = add_months(AS_OF_MONTH, -1)
    current_mrr_by_customer = {
        customer_id: monthly_values.get(AS_OF_MONTH, 0)
        for customer_id, monthly_values in customer_month_mrr.items()
    }
    previous_mrr_by_customer = {
        customer_id: monthly_values.get(previous_month, 0)
        for customer_id, monthly_values in customer_month_mrr.items()
    }
    current_mrr = round(sum(current_mrr_by_customer.values()))
    active_customers = sum(1 for value in current_mrr_by_customer.values() if value > 0)
    prior_base = sum(previous_mrr_by_customer.values()) or 1
    retained = sum(
        min(current_mrr_by_customer.get(customer_id, 0), previous)
        for customer_id, previous in previous_mrr_by_customer.items()
        if previous > 0
    )
    expanded = sum(
        current_mrr_by_customer.get(customer_id, 0)
        for customer_id, previous in previous_mrr_by_customer.items()
        if previous > 0
    )

    for row in movement["months"][-12:]:
        month = _parse_month(row["month"])
        active = sum(
            1 for monthly_values in customer_month_mrr.values() if monthly_values.get(month, 0) > 0
        )
        trend.append(
            {
                "month": row["month"],
                "mrr": row["ending_mrr"],
                "net_new_mrr": row["net_new_mrr"],
                "active_customers": active,
            }
        )

    return {
        "tenant_id": tenant_id,
        "as_of_month": AS_OF_MONTH.isoformat(),
        "current": {
            "mrr": current_mrr,
            "arr": current_mrr * 12,
            "net_new_mrr": movement["months"][-1]["net_new_mrr"],
            "nrr": round(expanded / prior_base, 3),
            "grr": round(retained / prior_base, 3),
            "logo_churn_pct": _logo_churn(previous_mrr_by_customer, current_mrr_by_customer),
            "arpa": round(current_mrr / active_customers) if active_customers else 0,
            "active_customers": active_customers,
            "risk_weighted_mrr": 0,
        },
        "trend": trend,
    }


def _cohort_payload(
    tenant_id: str,
    months: list[date],
    customers: dict[str, dict[str, Any]],
    customer_month_mrr: dict[str, dict[date, float]],
) -> dict[str, Any]:
    cohorts: dict[date, list[str]] = defaultdict(list)
    for customer_id, row in customers.items():
        cohorts[_parse_month(str(row["created"]))].append(customer_id)

    payload = []
    for cohort_month in sorted(cohorts)[-10:]:
        members = cohorts[cohort_month]
        values = []
        for age in range(0, min(12, len(months))):
            target_month = add_months(cohort_month, age)
            if target_month > AS_OF_MONTH:
                break
            retained = sum(
                1
                for customer_id in members
                if customer_month_mrr.get(customer_id, {}).get(target_month, 0) > 0
            )
            values.append(
                {
                    "age_month": age,
                    "retention_pct": round(retained / len(members), 3) if members else 0,
                    "retained_customers": retained,
                }
            )
        payload.append(
            {
                "cohort": cohort_month.isoformat(),
                "customers": len(members),
                "values": values,
            }
        )

    return {"tenant_id": tenant_id, "cohorts": payload}


def _risk_payload(
    tenant_id: str,
    dataset: dict[str, list[dict[str, Any]]],
    customers: dict[str, dict[str, Any]],
    customer_month_mrr: dict[str, dict[date, float]],
) -> dict[str, Any]:
    recent_months = {add_months(AS_OF_MONTH, -offset) for offset in range(0, 4)}
    failed_invoices: dict[str, int] = defaultdict(int)
    for invoice in dataset["invoices"]:
        if invoice["tenant_id"] != tenant_id:
            continue
        if _parse_month(str(invoice["created"])) in recent_months and invoice["paid"] == "false":
            failed_invoices[str(invoice["customer_id"])] += 1

    accounts = []
    for customer_id, monthly_values in customer_month_mrr.items():
        current_mrr = monthly_values.get(AS_OF_MONTH, 0)
        if current_mrr <= 0:
            continue
        previous_mrr = monthly_values.get(add_months(AS_OF_MONTH, -1), 0)
        score = failed_invoices[customer_id] * 25
        reasons = []
        if failed_invoices[customer_id]:
            reasons.append("failed invoice")
        if current_mrr < previous_mrr:
            score += 30
            reasons.append("recent contraction")
        if current_mrr >= 499:
            score += 12
            reasons.append("large account")
        if not reasons:
            score += 8
            reasons.append("watchlist")

        risk_score = min(100, score)
        accounts.append(
            {
                "customer_id": customer_id,
                "company": str(customers[customer_id]["company"]),
                "mrr": round(current_mrr),
                "risk_score": risk_score,
                "risk_band": _risk_band(risk_score),
                "reason_codes": reasons,
                "last_invoice_status": "open" if failed_invoices[customer_id] else "paid",
            }
        )

    accounts.sort(key=lambda row: (int(row["risk_score"]), int(row["mrr"])), reverse=True)
    return {"tenant_id": tenant_id, "accounts": accounts[:20]}


def _lineage_payload(tenant_id: str, dataset: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    tables = [
        {"name": f"raw.{name}", "rows": sum(1 for row in rows if row["tenant_id"] == tenant_id)}
        for name, rows in dataset.items()
    ]
    return {
        "tenant_id": tenant_id,
        "tables": tables,
        "metric_definitions": [
            {"metric": "MRR", "definition": "End-of-month active recurring revenue."},
            {"metric": "ARR", "definition": "MRR multiplied by 12."},
            {
                "metric": "Net New MRR",
                "definition": "New plus expansion minus contraction minus churn plus reactivation.",
            },
            {
                "metric": "Risk score",
                "definition": (
                    "Explainable 0 to 100 account risk score from invoice "
                    "and MRR signals."
                ),
            },
        ],
    }


def _logo_churn(previous: dict[str, float], current: dict[str, float]) -> float:
    starting = [customer_id for customer_id, value in previous.items() if value > 0]
    churned = [
        customer_id
        for customer_id in starting
        if previous.get(customer_id, 0) > 0 and current.get(customer_id, 0) == 0
    ]
    return round(len(churned) / len(starting), 3) if starting else 0


def _risk_band(score: int) -> str:
    if score >= 70:
        return "high"
    if score >= 35:
        return "medium"
    return "low"


def _parse_month(value: str) -> date:
    parsed = date.fromisoformat(value[:10])
    return date(parsed.year, parsed.month, 1)
