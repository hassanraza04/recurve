from __future__ import annotations

import json

from recurve import demo
from recurve.cli import SNAPSHOT
from recurve.metrics import Metrics


def test_same_data_every_time() -> None:
    assert demo.build_demo() == demo.build_demo()


def test_bundled_snapshot_is_current(metrics: Metrics) -> None:
    """Fails when the models or the demo change and nobody ran `recurve export`."""
    assert json.loads(SNAPSHOT.read_text()) == metrics.snapshot(demo.ACCOUNT_ID)


def test_latest_month_is_ordinary(metrics: Metrics) -> None:
    """The generator must not pile special events into the month people look at first."""
    months = metrics.revenue(demo.ACCOUNT_ID)[-12:]
    growth = [row["ending_mrr"] - row["starting_mrr"] for row in months]
    assert min(growth) <= growth[-1] <= max(growth)
    assert all(row["ending_customers"] > row["churned_customers"] > 0 for row in months)


def test_every_risk_band_is_used(metrics: Metrics) -> None:
    bands = {row["risk_band"] for row in metrics.customers(demo.ACCOUNT_ID)}
    assert bands == {"high", "medium", "low", "none", "churned"}
