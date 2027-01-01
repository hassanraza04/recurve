"""Six customers small enough to check on paper.

Ada     $100 a month from 10 Jan 2024. Upgrades to $300 on 20 Mar, mid-period.
Ben     $1,200 a year from 5 Jan 2024, so $100 a month. Renews.
Cy      $100 a month from 15 Jan 2024. Cancels, and the last period ends 15 Apr.
        Comes back on 1 Jul.
Dee     $300 a month from 1 Feb 2024 with 50% off until 1 Aug.
        Moves down to $100 on 1 Jan 2025 and hasn't paid that invoice.
Eve     Starts a free trial on 1 Mar 2024 and never pays.
Fay     $100 a month from 31 Jan 2024. Cancels from 28 Feb 2025.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from recurve.demo import add_months

ACCOUNT_ID = "example"
BASIC, PRO, YEARLY = "price_basic", "price_pro", "price_yearly"
AMOUNTS = {BASIC: 10000, PRO: 30000, YEARLY: 120000}


class Book:
    def __init__(self, as_of: datetime) -> None:
        self.as_of = as_of
        self.customers: list[dict[str, Any]] = []
        self.subscriptions: list[dict[str, Any]] = []
        self.invoices: list[dict[str, Any]] = []
        self.lines: list[dict[str, Any]] = []

    def customer(self, name: str, created: datetime) -> None:
        self.customers.append({"id": name, "name": name.title(), "created": created})

    def subscribe(self, customer: str, start: datetime, number: int = 1, **changes: Any) -> str:
        sub = f"{customer}_sub{number}"
        base = {"id": sub, "customer_id": customer, "status": "active", "start_date": start}
        self.subscriptions.append(base | changes)
        return sub

    def bill(
        self,
        sub: str,
        price: str,
        start: datetime,
        end: datetime,
        *,
        amount: int | None = None,
        discount: int = 0,
        status: str = "paid",
        proration: bool = False,
    ) -> None:
        number = len(self.invoices) + 1
        gross = AMOUNTS[price] if amount is None else amount
        due = max(0, gross - discount)
        self.invoices.append(
            {
                "id": f"in_{number}",
                "customer_id": sub.split("_")[0],
                "status": status,
                "created": start,
                "paid_at": start if status == "paid" else None,
                "amount_due": due,
                "amount_paid": due if status == "paid" else 0,
                "attempt_count": 1,
            }
        )
        self.lines.append(
            {
                "id": f"il_{number}",
                "invoice_id": f"in_{number}",
                "subscription_id": sub,
                "subscription_item_id": f"{sub}_item",
                "price_id": price,
                "quantity": 1,
                "amount": gross,
                "discount_amount": discount,
                "proration": proration,
                "period_start": start,
                "period_end": end,
            }
        )

    def bill_monthly(self, sub: str, price: str, start: datetime, until: datetime, **kw: Any):
        month = 0
        while (at := add_months(start, month)) < min(until, self.as_of):
            month += 1
            self.bill(sub, price, at, add_months(start, month), **kw)


def example_data(as_of: datetime) -> dict[str, list[dict[str, Any]]]:
    book = Book(as_of)
    forever = datetime(2099, 1, 1)

    ada = datetime(2024, 1, 10)
    book.customer("ada", ada)
    sub = book.subscribe("ada", ada)
    book.bill_monthly(sub, BASIC, ada, datetime(2024, 4, 10))
    change, period_end = datetime(2024, 3, 20), datetime(2024, 4, 10)
    book.bill(sub, BASIC, change, period_end, amount=-6774, proration=True)
    book.bill(sub, PRO, change, period_end, amount=20323, proration=True)
    book.bill_monthly(sub, PRO, period_end, forever)

    ben = datetime(2024, 1, 5)
    book.customer("ben", ben)
    sub = book.subscribe("ben", ben)
    book.bill(sub, YEARLY, ben, datetime(2025, 1, 5))
    book.bill(sub, YEARLY, datetime(2025, 1, 5), datetime(2026, 1, 5))

    cy, left, back = datetime(2024, 1, 15), datetime(2024, 4, 15), datetime(2024, 7, 1)
    book.customer("cy", cy)
    sub = book.subscribe("cy", cy, status="canceled", ended_at=left)
    book.bill_monthly(sub, BASIC, cy, left)
    sub = book.subscribe("cy", back, 2)
    book.bill_monthly(sub, BASIC, back, forever)

    dee, full_price, lower = datetime(2024, 2, 1), datetime(2024, 8, 1), datetime(2025, 1, 1)
    book.customer("dee", dee)
    sub = book.subscribe("dee", dee)
    book.bill_monthly(sub, PRO, dee, full_price, discount=15000)
    book.bill_monthly(sub, PRO, full_price, lower)
    book.bill(sub, BASIC, lower, datetime(2025, 2, 1), status="open")
    book.bill(sub, BASIC, datetime(2025, 2, 1), datetime(2025, 3, 1))

    eve = datetime(2024, 3, 1)
    book.customer("eve", eve)
    sub = book.subscribe("eve", eve, status="canceled", ended_at=datetime(2024, 3, 15))
    book.bill(sub, BASIC, eve, datetime(2024, 3, 15), amount=0)

    fay = datetime(2024, 1, 31)
    book.customer("fay", fay)
    sub = book.subscribe("fay", fay, cancel_at=datetime(2025, 2, 28))
    book.bill_monthly(sub, BASIC, fay, forever)

    return {
        "accounts": [
            {
                "name": "Example",
                "source": "demo",
                "currency": "usd",
                "minor_units": 100,
                "as_of": as_of,
            }
        ],
        "customers": book.customers,
        "prices": [
            {
                "id": price,
                "product_name": price.removeprefix("price_").title(),
                "unit_amount": amount,
                "interval": "year" if price == YEARLY else "month",
                "interval_count": 1,
                "usage_type": "licensed",
            }
            for price, amount in AMOUNTS.items()
        ],
        "subscriptions": book.subscriptions,
        "invoices": book.invoices,
        "invoice_lines": book.lines,
    }
