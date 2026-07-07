from __future__ import annotations

from collections import Counter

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
