from __future__ import annotations

from datetime import datetime
from pathlib import Path

import duckdb
import pytest

from recurve.metrics import Metrics
from recurve.warehouse import load_raw
from tests.example import ACCOUNT_ID, example_data

AS_OF = datetime(2024, 3, 31)


def _count(path: Path, table: str) -> dict[str, int]:
    with duckdb.connect(str(path)) as conn:
        sql = f"select account_id, count(*) from raw.{table} group by account_id"
        return dict(conn.execute(sql).fetchall())


def test_loading_twice_does_not_duplicate(tmp_path: Path) -> None:
    path = tmp_path / "w.duckdb"
    load_raw(path, "a", example_data(AS_OF))
    before = _count(path, "invoices")
    load_raw(path, "a", example_data(AS_OF))
    assert _count(path, "invoices") == before


def test_loading_one_account_keeps_the_other(tmp_path: Path) -> None:
    path = tmp_path / "w.duckdb"
    load_raw(path, "a", example_data(AS_OF))
    load_raw(path, "b", {**example_data(AS_OF), "customers": []})
    assert _count(path, "customers") == {"a": 6}
    assert set(_count(path, "invoices")) == {"a", "b"}


def test_failed_load_keeps_previous_data(tmp_path: Path) -> None:
    path = tmp_path / "w.duckdb"
    load_raw(path, "a", example_data(AS_OF))
    broken = {**example_data(AS_OF), "invoice_lines": [{"id": "no amount"}]}
    with pytest.raises(duckdb.ConstraintException):
        load_raw(path, "a", broken)
    assert _count(path, "customers") == {"a": 6}


def test_accounts_do_not_mix(metrics: Metrics) -> None:
    demo_names = {row["id"] for row in metrics.customers("demo")}
    example_names = {row["id"] for row in metrics.customers(ACCOUNT_ID)}
    assert not demo_names & example_names
    assert metrics.revenue(ACCOUNT_ID)[-1]["ending_mrr"] == 700
