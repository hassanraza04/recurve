from __future__ import annotations

from collections import Counter

from pipeline.ingest.demo_metrics import build_demo_metrics
from pipeline.ingest.seed_billing import (
    DEMO_TENANT_ID,
    SECONDARY_TENANT_ID,
    build_demo_dataset,
)


def _all_rows(dataset: dict[str, list[dict[str, object]]]) -> list[dict[str, object]]:
    return [row for rows in dataset.values() for row in rows]


def test_demo_dataset_is_deterministic() -> None:
    first = build_demo_dataset()
    second = build_demo_dataset()

    assert first == second


def test_every_raw_row_has_a_tenant_id() -> None:
    dataset = build_demo_dataset()

    assert dataset
    assert all(row.get("tenant_id") for row in _all_rows(dataset))


def test_demo_dataset_contains_required_business_events() -> None:
    dataset = build_demo_dataset()
    demo_subscriptions = [
        row for row in dataset["subscriptions"] if row["tenant_id"] == DEMO_TENANT_ID
    ]
    metadata = Counter(str(row["metadata_event"]) for row in demo_subscriptions)

    assert metadata["signup"] > 0
    assert metadata["upgrade"] > 0
    assert metadata["downgrade"] > 0
    assert metadata["churn"] > 0
    assert metadata["reactivation"] > 0
    assert any(
        row["tenant_id"] == DEMO_TENANT_ID and row["status"] == "open"
        for row in dataset["invoices"]
    )


def test_dataset_includes_second_tenant_for_isolation_checks() -> None:
    dataset = build_demo_dataset()
    tenant_ids = {str(row["tenant_id"]) for row in _all_rows(dataset)}

    assert {DEMO_TENANT_ID, SECONDARY_TENANT_ID}.issubset(tenant_ids)


def test_demo_metrics_surface_recent_revenue_story() -> None:
    metrics = build_demo_metrics(build_demo_dataset())
    current = metrics["overview"]["current"]
    latest = metrics["movement"]["months"][-1]

    assert current["nrr"] > 1.02
    assert 0.85 <= current["grr"] < 1
    assert current["logo_churn_pct"] > 0
    assert latest["expansion"] > 0
    assert latest["contraction"] < 0
    assert latest["churn"] < 0
    assert latest["reactivation"] > 0


def test_demo_cohorts_have_imperfect_retention() -> None:
    metrics = build_demo_metrics(build_demo_dataset())
    retention_values = [
        value["retention_pct"]
        for cohort in metrics["cohorts"]["cohorts"]
        for value in cohort["values"]
        if value["age_month"] >= 2
    ]

    assert any(0.55 <= value < 0.95 for value in retention_values)
    assert len(set(retention_values)) >= 4


def test_demo_risk_accounts_have_clear_reason_mix() -> None:
    metrics = build_demo_metrics(build_demo_dataset())
    accounts = metrics["at_risk"]["accounts"]
    reason_codes = {reason for account in accounts for reason in account["reason_codes"]}

    assert any(account["risk_band"] == "high" for account in accounts)
    assert "failed invoice" in reason_codes
    assert "recent contraction" in reason_codes
    assert "large account" in reason_codes
