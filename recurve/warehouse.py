"""The raw layer: table definitions and idempotent loads into DuckDB."""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WAREHOUSE = ROOT / "data" / "recurve.duckdb"
BATCH = 500

# Money is stored in the currency's smallest unit, as Stripe sends it.
# Timestamps are UTC without a zone.
RAW_TABLES: dict[str, dict[str, str]] = {
    "accounts": {
        "account_id": "varchar not null",
        "name": "varchar not null",
        "source": "varchar not null",
        "currency": "varchar not null",
        "minor_units": "integer not null",
        "as_of": "timestamp not null",
    },
    "customers": {
        "account_id": "varchar not null",
        "id": "varchar not null",
        "name": "varchar",
        "email": "varchar",
        "country": "varchar",
        "created": "timestamp not null",
    },
    "prices": {
        "account_id": "varchar not null",
        "id": "varchar not null",
        "product_name": "varchar",
        "unit_amount": "decimal(18, 4)",
        "interval": "varchar",
        "interval_count": "integer",
        "usage_type": "varchar",
    },
    "subscriptions": {
        "account_id": "varchar not null",
        "id": "varchar not null",
        "customer_id": "varchar not null",
        "status": "varchar not null",
        "start_date": "timestamp not null",
        "trial_end": "timestamp",
        "cancel_at": "timestamp",
        "canceled_at": "timestamp",
        "ended_at": "timestamp",
    },
    "invoices": {
        "account_id": "varchar not null",
        "id": "varchar not null",
        "customer_id": "varchar not null",
        "status": "varchar not null",
        "created": "timestamp not null",
        "paid_at": "timestamp",
        "amount_due": "bigint not null",
        "amount_paid": "bigint not null",
        "attempt_count": "integer not null",
    },
    "invoice_lines": {
        "account_id": "varchar not null",
        "id": "varchar not null",
        "invoice_id": "varchar not null",
        "subscription_id": "varchar",
        "subscription_item_id": "varchar",
        "price_id": "varchar",
        "quantity": "decimal(18, 4)",
        "amount": "bigint not null",
        "discount_amount": "bigint not null",
        "proration": "boolean not null",
        "period_start": "timestamp not null",
        "period_end": "timestamp not null",
    },
}

RawData = Mapping[str, Iterable[Mapping[str, Any]]]


def warehouse_path() -> Path:
    return Path(os.environ.get("RECURVE_WAREHOUSE", DEFAULT_WAREHOUSE)).resolve()


def load_raw(path: Path, account_id: str, data: RawData) -> dict[str, int]:
    """Replace one account's raw rows, leaving every other account alone.

    The whole load is one transaction, so a failure keeps the previous data.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    with duckdb.connect(str(path)) as conn:
        conn.execute("begin")
        conn.execute("create schema if not exists raw")
        for table, columns in RAW_TABLES.items():
            ddl = ", ".join(f'"{name}" {kind}' for name, kind in columns.items())
            conn.execute(f"create table if not exists raw.{table} ({ddl})")
            conn.execute(f"delete from raw.{table} where account_id = ?", [account_id])
            rows = [[account_id, *(row.get(c) for c in list(columns)[1:])] for row in data[table]]
            marks = f"({', '.join('?' for _ in columns)})"
            for start in range(0, len(rows), BATCH):
                batch = rows[start : start + BATCH]
                conn.execute(
                    f"insert into raw.{table} values {', '.join([marks] * len(batch))}",
                    [value for row in batch for value in row],
                )
            counts[table] = len(rows)
        conn.execute("commit")
    return counts
