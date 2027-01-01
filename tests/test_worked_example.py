"""The expected values here were worked out by hand from the story in example.py."""

from __future__ import annotations

import pytest

from recurve.metrics import Metrics
from tests.example import ACCOUNT_ID


@pytest.fixture(scope="module")
def months(metrics: Metrics) -> dict[str, dict]:
    return {row["month"][:7]: row for row in metrics.revenue(ACCOUNT_ID)}


@pytest.fixture(scope="module")
def customers(metrics: Metrics) -> dict[str, dict]:
    return {row["id"]: row for row in metrics.customers(ACCOUNT_ID)}


@pytest.mark.parametrize(
    ("month", "expected"),
    [
        ("2024-01", 400),  # Ada, Ben, Cy and Fay at 100
        ("2024-02", 550),  # Dee joins at 300 less half
        ("2024-03", 750),  # Ada moves to 300 mid-period
        ("2024-04", 650),  # Cy is gone
        ("2024-07", 750),  # Cy is back
        ("2024-08", 900),  # Dee's discount ends
        ("2025-01", 700),  # Dee moves down to 100
        ("2025-02", 700),
    ],
)
def test_mrr(months: dict[str, dict], month: str, expected: float) -> None:
    assert months[month]["ending_mrr"] == expected


@pytest.mark.parametrize(
    ("month", "movement", "expected"),
    [
        ("2024-01", "new_mrr", 400),
        ("2024-02", "new_mrr", 150),
        ("2024-03", "expansion_mrr", 200),
        ("2024-04", "churned_mrr", -100),
        ("2024-07", "reactivation_mrr", 100),
        ("2024-08", "expansion_mrr", 150),
        ("2025-01", "contraction_mrr", -200),
    ],
)
def test_movement(months: dict[str, dict], month: str, movement: str, expected: float) -> None:
    parts = ["new_mrr", "expansion_mrr", "reactivation_mrr", "contraction_mrr", "churned_mrr"]
    assert {part: months[month][part] for part in parts} == {
        part: expected if part == movement else 0 for part in parts
    }


def test_retention_compares_with_twelve_months_earlier(months: dict[str, dict]) -> None:
    assert months["2024-12"]["net_revenue_retention"] is None
    # January 2024 had 400: Ada, Ben, Cy and Fay. A year later they pay 600.
    assert months["2025-01"]["net_revenue_retention"] == 1.5
    assert months["2025-01"]["gross_revenue_retention"] == 1
    # February 2024 had 550, and Dee paid 150 of it. Dee now pays 100.
    assert months["2025-02"]["net_revenue_retention"] == round(700 / 550, 4)
    assert months["2025-02"]["gross_revenue_retention"] == round(500 / 550, 4)


def test_customer_churn(months: dict[str, dict]) -> None:
    assert months["2024-04"]["starting_customers"] == 5
    assert months["2024-04"]["customer_churn_rate"] == 0.2


def test_trial_that_never_paid_is_not_a_customer(customers: dict[str, dict]) -> None:
    assert set(customers) == {"ada", "ben", "cy", "dee", "fay"}


def test_cohorts_start_at_the_first_payment(metrics: Metrics) -> None:
    january, february = metrics.cohorts(ACCOUNT_ID)
    assert january["month"] == "2024-01-01"
    assert [age["customers"] for age in january["ages"][:7]] == [4, 4, 4, 3, 3, 3, 4]
    assert january["ages"][3]["customer_retention"] == 0.75
    assert january["ages"][3]["revenue_retention"] == 1.25
    assert february["ages"][0]["customers"] == 1


def test_risk_reasons(customers: dict[str, dict]) -> None:
    reasons = {
        name: {signal["signal"]: signal["points"] for signal in row["risk_signals"]}
        for name, row in customers.items()
    }
    assert reasons["dee"] == {"unpaid_invoice": 35, "downgraded": 25}
    assert reasons["fay"] == {"cancelling": 60}
    assert reasons["ada"] == {}
    assert customers["dee"]["risk_score"] == 60
    assert customers["dee"]["risk_band"] == "high"
    assert customers["ada"]["risk_band"] == "none"


def test_customer_details(customers: dict[str, dict]) -> None:
    ada = customers["ada"]
    assert ada["plan"] == "Pro"
    assert ada["mrr"] == 300
    assert ada["mrr_history"] == [100, 100, *[300] * 12]
    assert len(ada["invoices"]) == 6
    assert ada["invoices"][0] == {"date": "2025-02-10", "status": "paid", "amount": 300}
