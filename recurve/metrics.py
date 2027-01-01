"""Read finished metrics from the marts.

Nothing is calculated here. If a number needs a formula, it belongs in dbt.
"""

from __future__ import annotations

from collections import defaultdict
from contextlib import closing
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

RECENT_INVOICES = 6

Row = dict[str, Any]


class WarehouseNotReady(RuntimeError):
    """The warehouse file or its marts do not exist yet."""


class UnknownAccount(LookupError):
    """No data has been loaded for this account."""


class Metrics:
    def __init__(self, path: Path) -> None:
        self.path = path

    def accounts(self) -> list[Row]:
        return self._rows(
            """
            select account_id as id, account_name as name, source, currency, as_of
            from staging.stg_accounts
            order by account_id
            """
        )

    def account(self, account_id: str) -> Row:
        for account in self.accounts():
            if account["id"] == account_id:
                return account
        raise UnknownAccount(account_id)

    def revenue(self, account_id: str) -> list[Row]:
        self.account(account_id)
        return self._rows(
            """
            select * exclude (account_id)
            from marts.fct_monthly_revenue
            where account_id = ?
            order by month
            """,
            account_id,
        )

    def cohorts(self, account_id: str) -> list[Row]:
        self.account(account_id)
        rows = self._rows(
            """
            select * exclude (account_id)
            from marts.fct_cohort_retention
            where account_id = ?
            order by cohort_month, months_since_start
            """,
            account_id,
        )
        cohorts: dict[str, list[Row]] = defaultdict(list)
        for row in rows:
            cohorts[row.pop("cohort_month")].append(row)
        return [{"month": month, "ages": ages} for month, ages in cohorts.items()]

    def customers(self, account_id: str) -> list[Row]:
        """Every paying or churned customer, with MRR history, risk reasons and invoices."""
        self.account(account_id)
        customers = self._rows(
            """
            select
                customer_id as id,
                customer_name as name,
                country,
                plan_name as plan,
                billing_interval,
                first_month,
                mrr,
                risk_score,
                risk_band
            from marts.dim_customers
            where account_id = ?
            order by mrr desc, customer_name
            """,
            account_id,
        )
        history = self._grouped(
            """
            select customer_id, mrr
            from marts.fct_customer_mrr
            where account_id = ?
            order by customer_id, month
            """,
            account_id,
        )
        signals = self._grouped(
            """
            select customer_id, signal, points, signal_at as at
            from marts.fct_risk_signals
            where account_id = ?
            order by customer_id, points desc, signal
            """,
            account_id,
        )
        invoices = self._grouped(
            f"""
            select customer_id, created_at as date, status, amount_due as amount
            from marts.fct_invoices
            where account_id = ?
            qualify row_number() over (
                partition by customer_id order by created_at desc, invoice_id desc
            ) <= {RECENT_INVOICES}
            order by customer_id, created_at desc, invoice_id desc
            """,
            account_id,
        )
        for customer in customers:
            key = customer["id"]
            customer["mrr_history"] = [row["mrr"] for row in history[key]]
            customer["risk_signals"] = signals[key]
            customer["invoices"] = invoices[key]
        return customers

    def sources(self, account_id: str) -> list[Row]:
        """Row counts for each layer, so a reader can see what the numbers rest on."""
        self.account(account_id)
        tables = self._rows(
            """
            select table_schema as layer, table_name as name
            from information_schema.tables
            where table_schema in ('raw', 'marts') and table_name != 'accounts'
            order by table_schema desc, table_name
            """
        )
        for table in tables:
            counted = self._rows(
                f'select count(*) as n from "{table["layer"]}"."{table["name"]}" '
                "where account_id = ?",
                account_id,
            )
            table["rows"] = counted[0]["n"]
        return tables

    def snapshot(self, account_id: str) -> Row:
        """Everything the dashboard needs, in one document."""
        return {
            "account": self.account(account_id),
            "revenue": self.revenue(account_id),
            "cohorts": self.cohorts(account_id),
            "customers": self.customers(account_id),
            "sources": self.sources(account_id),
        }

    def _grouped(self, sql: str, account_id: str) -> dict[str, list[Row]]:
        groups: dict[str, list[Row]] = defaultdict(list)
        for row in self._rows(sql, account_id):
            groups[row.pop("customer_id")].append(row)
        return groups

    def _rows(self, sql: str, *params: Any) -> list[Row]:
        if not self.path.exists():
            raise WarehouseNotReady(f"No warehouse at {self.path}. Run `recurve demo` first.")
        try:
            with closing(duckdb.connect(str(self.path), read_only=True)) as conn:
                cursor = conn.execute(sql, list(params))
                names = [column[0] for column in cursor.description]
                return [
                    {name: _plain(value) for name, value in zip(names, row, strict=True)}
                    for row in cursor.fetchall()
                ]
        except duckdb.CatalogException as exc:
            raise WarehouseNotReady("The models are not built. Run `recurve build`.") from exc


def _plain(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value
