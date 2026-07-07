"""Read-only metrics repositories for the dashboard API."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol

DEMO_TENANT_ID = "demo"


class MetricsRepository(Protocol):
    def overview(self, tenant_id: str) -> dict[str, Any]:
        ...

    def movement(self, tenant_id: str) -> dict[str, Any]:
        ...

    def cohorts(self, tenant_id: str) -> dict[str, Any]:
        ...

    def at_risk(self, tenant_id: str) -> dict[str, Any]:
        ...

    def lineage(self, tenant_id: str) -> dict[str, Any]:
        ...


class HostedDemoTenantError(ValueError):
    """Raised when static hosted mode is asked for any tenant except demo."""


class StaticMetricsRepository:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self._payload: dict[str, Any] | None = None

    def overview(self, tenant_id: str) -> dict[str, Any]:
        return self._section(tenant_id, "overview")

    def movement(self, tenant_id: str) -> dict[str, Any]:
        return self._section(tenant_id, "movement")

    def cohorts(self, tenant_id: str) -> dict[str, Any]:
        return self._section(tenant_id, "cohorts")

    def at_risk(self, tenant_id: str) -> dict[str, Any]:
        return self._section(tenant_id, "at_risk")

    def lineage(self, tenant_id: str) -> dict[str, Any]:
        return self._section(tenant_id, "lineage")

    def _section(self, tenant_id: str, name: str) -> dict[str, Any]:
        if tenant_id != DEMO_TENANT_ID:
            raise HostedDemoTenantError("The hosted demo only serves tenant 'demo'.")
        payload = self._load()
        section = payload[name]
        if isinstance(section, dict):
            return section
        raise KeyError(name)

    def _load(self) -> dict[str, Any]:
        if self._payload is None:
            self._payload = json.loads(self.path.read_text(encoding="utf-8"))
        return self._payload


class DuckDBMetricsRepository:
    def __init__(self, warehouse_path: str) -> None:
        self.warehouse_path = warehouse_path

    def overview(self, tenant_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            latest_month = _scalar(
                conn.execute(
                    """
                    select max(month_date)
                    from marts.fct_mrr_monthly
                    where tenant_id = ?
                    """,
                    [tenant_id],
                ).fetchone()
            )
            row = conn.execute(
                """
                select
                    sum(mrr) as mrr,
                    sum(mrr_delta) as net_new_mrr,
                    sum(case when mrr > 0 then 1 else 0 end) as active_customers,
                    sum(case when movement_type = 'churn' then 1 else 0 end) as churned_logos,
                    sum(case when prev_mrr > 0 then 1 else 0 end) as starting_logos,
                    sum(case when prev_mrr > 0 then mrr else 0 end) as retained_plus_expansion,
                    sum(case when prev_mrr > 0 then least(mrr, prev_mrr) else 0 end) as retained
                from marts.fct_mrr_monthly
                where tenant_id = ? and month_date = ?
                """,
                [tenant_id, latest_month],
            ).fetchone()
            current = _overview_current(row)
            current["risk_weighted_mrr"] = _scalar(
                conn.execute(
                    """
                    select coalesce(sum(mrr_at_risk * risk_score / 100), 0)
                    from marts.mart_risk_scores
                    where tenant_id = ?
                    """,
                    [tenant_id],
                ).fetchone()
            )
            trend = conn.execute(
                """
                select
                    month_date as month,
                    sum(mrr) as mrr,
                    sum(mrr_delta) as net_new_mrr,
                    sum(case when mrr > 0 then 1 else 0 end) as active_customers
                from marts.fct_mrr_monthly
                where tenant_id = ?
                group by 1
                order by 1 desc
                limit 12
                """,
                [tenant_id],
            ).fetchall()

        return {
            "tenant_id": tenant_id,
            "as_of_month": str(latest_month),
            "current": current,
            "trend": [
                {
                    "month": str(row[0]),
                    "mrr": round(row[1] or 0),
                    "net_new_mrr": round(row[2] or 0),
                    "active_customers": row[3] or 0,
                }
                for row in reversed(trend)
            ],
        }

    def movement(self, tenant_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                select
                    month_date,
                    sum(prev_mrr) as starting_mrr,
                    sum(case when movement_type = 'new' then mrr_delta else 0 end) as new,
                    sum(
                        case when movement_type = 'expansion' then mrr_delta else 0 end
                    ) as expansion,
                    sum(
                        case when movement_type = 'contraction' then mrr_delta else 0 end
                    ) as contraction,
                    sum(case when movement_type = 'churn' then mrr_delta else 0 end) as churn,
                    sum(
                        case when movement_type = 'reactivation' then mrr_delta else 0 end
                    ) as reactivation,
                    sum(mrr) as ending_mrr,
                    sum(mrr_delta) as net_new_mrr
                from marts.fct_mrr_monthly
                where tenant_id = ?
                group by 1
                order by 1
                """,
                [tenant_id],
            ).fetchall()

        months = [_movement_row(row) for row in rows]
        latest = months[-1].copy() if months else {}
        for key in ["month", "starting_mrr", "ending_mrr", "net_new_mrr"]:
            latest.pop(key, None)
        return {"tenant_id": tenant_id, "months": months, "latest": latest}

    def cohorts(self, tenant_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                with cohort_rows as (
                    select
                        date_trunc('month', customers.signup_date)::date as cohort,
                        date_diff(
                            'month',
                            date_trunc('month', customers.signup_date),
                            mrr.month_date
                        )
                            as age_month,
                        customers.customer_key,
                        mrr.mrr > 0 as retained
                    from marts.dim_customer as customers
                    inner join marts.fct_mrr_monthly as mrr
                        on customers.tenant_id = mrr.tenant_id
                        and customers.customer_key = mrr.customer_key
                    where customers.tenant_id = ?
                )
                select
                    cohort,
                    age_month,
                    count(distinct customer_key) as customers,
                    sum(case when retained then 1 else 0 end) as retained_customers
                from cohort_rows
                where age_month between 0 and 11
                group by 1, 2
                order by 1 desc, 2
                """,
                [tenant_id],
            ).fetchall()

        return {"tenant_id": tenant_id, "cohorts": _cohort_rows(rows)}

    def at_risk(self, tenant_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                select
                    scores.customer_key,
                    customers.company,
                    scores.mrr_at_risk,
                    scores.risk_score,
                    scores.risk_band,
                    scores.reason_codes
                from marts.mart_risk_scores as scores
                inner join marts.dim_customer as customers
                    on scores.tenant_id = customers.tenant_id
                    and scores.customer_key = customers.customer_key
                where scores.tenant_id = ?
                order by scores.risk_score desc, scores.mrr_at_risk desc
                limit 20
                """,
                [tenant_id],
            ).fetchall()

        return {
            "tenant_id": tenant_id,
            "accounts": [
                {
                    "customer_id": row[0],
                    "company": row[1],
                    "mrr": round(row[2] or 0),
                    "risk_score": round(row[3] or 0),
                    "risk_band": row[4],
                    "reason_codes": [reason for reason in str(row[5]).split(",") if reason],
                    "last_invoice_status": "open" if "failed invoice" in str(row[5]) else "paid",
                }
                for row in rows
            ],
        }

    def lineage(self, tenant_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            tables = []
            for table_name in [
                "dim_customer",
                "dim_plan",
                "fct_mrr_monthly",
                "fct_invoice",
                "mart_risk_scores",
            ]:
                count = _scalar(
                    conn.execute(
                        f"select count(*) from marts.{table_name} where tenant_id = ?",
                        [tenant_id],
                    ).fetchone()
                )
                tables.append({"name": f"marts.{table_name}", "rows": count})

        return {
            "tenant_id": tenant_id,
            "tables": tables,
            "metric_definitions": [
                {"metric": "MRR", "definition": "End-of-month active recurring revenue."},
                {"metric": "ARR", "definition": "MRR multiplied by 12."},
                {
                    "metric": "Net New MRR",
                    "definition": (
                        "New plus expansion minus contraction minus churn "
                        "plus reactivation."
                    ),
                },
                {
                    "metric": "Risk score",
                    "definition": "Explainable 0 to 100 account risk score.",
                },
            ],
        }

    def _connect(self) -> Any:
        try:
            import duckdb
        except ModuleNotFoundError as exc:  # pragma: no cover - depends on local setup
            raise RuntimeError("DuckDB is required for RECURVE_METRICS_MODE=duckdb.") from exc

        return duckdb.connect(self.warehouse_path, read_only=True)


def build_metrics_repository(
    metrics_mode: str,
    warehouse_path: str,
    static_path: str,
) -> MetricsRepository:
    if metrics_mode == "duckdb":
        return DuckDBMetricsRepository(warehouse_path)
    return StaticMetricsRepository(static_path)


def _overview_current(row: tuple[Any, ...] | None) -> dict[str, Any]:
    values = row or (0, 0, 0, 0, 0, 0, 0)
    mrr = round(values[0] or 0)
    active_customers = values[2] or 0
    starting_logos = values[4] or 0
    prior_base = values[4] or 1
    return {
        "mrr": mrr,
        "arr": mrr * 12,
        "net_new_mrr": round(values[1] or 0),
        "nrr": round((values[5] or 0) / prior_base, 3),
        "grr": round((values[6] or 0) / prior_base, 3),
        "logo_churn_pct": round((values[3] or 0) / starting_logos, 3) if starting_logos else 0,
        "arpa": round(mrr / active_customers) if active_customers else 0,
        "active_customers": active_customers,
    }


def _movement_row(row: tuple[Any, ...]) -> dict[str, Any]:
    return {
        "month": str(row[0]),
        "starting_mrr": round(row[1] or 0),
        "new": round(row[2] or 0),
        "expansion": round(row[3] or 0),
        "contraction": round(row[4] or 0),
        "churn": round(row[5] or 0),
        "reactivation": round(row[6] or 0),
        "ending_mrr": round(row[7] or 0),
        "net_new_mrr": round(row[8] or 0),
    }


def _cohort_rows(rows: list[tuple[Any, ...]]) -> list[dict[str, Any]]:
    cohorts: dict[str, dict[str, Any]] = {}
    for cohort, age_month, customers, retained in rows:
        cohort_key = str(cohort)
        entry = cohorts.setdefault(
            cohort_key,
            {"cohort": cohort_key, "customers": customers, "values": []},
        )
        entry["values"].append(
            {
                "age_month": age_month,
                "retention_pct": round((retained or 0) / customers, 3) if customers else 0,
                "retained_customers": retained or 0,
            }
        )
    return list(cohorts.values())


def _scalar(row: tuple[Any, ...] | None) -> Any:
    return row[0] if row else 0
