"""Copy billing data from a Stripe test account into the raw tables.

Only test keys are accepted. The key is read from the environment, used for
read requests, and never written anywhere.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import stripe

API_VERSION = "2026-06-24.dahlia"
TEST_KEY_PREFIXES = ("sk_test_", "rk_test_")
ZERO_DECIMAL = set("bif clp djf gnf jpy kmf krw mga pyg rwf ugx vnd vuv xaf xof xpf".split())
THREE_DECIMAL = {"bhd", "jod", "kwd", "omr", "tnd"}
PAGE = 100

Row = dict[str, Any]


class ImportRefused(ValueError):
    """The import can't run as asked. The message says what to change."""


def make_client(api_key: str, http_client: stripe.HTTPClient | None = None) -> stripe.StripeClient:
    if not api_key:
        raise ImportRefused("Set STRIPE_API_KEY to a Stripe test key.")
    if not api_key.startswith(TEST_KEY_PREFIXES):
        raise ImportRefused("Only Stripe test keys work here (sk_test_ or rk_test_).")
    return stripe.StripeClient(
        api_key, stripe_version=API_VERSION, http_client=http_client, max_network_retries=3
    )


def fetch(
    client: stripe.StripeClient, currency: str | None = None, now: datetime | None = None
) -> tuple[dict[str, list[Row]], list[str]]:
    """Return raw rows and a list of warnings about anything that was left out."""
    clocks = list(client.v1.test_helpers.test_clocks.list({"limit": PAGE}).auto_paging_iter())
    customers = [customer.to_dict() for customer in _customers(client, clocks)]
    subscriptions = list(_subscriptions(client, clocks))
    invoices = list(_invoices(client, customers, clocks))
    chosen = _pick_currency(invoices, currency)
    invoices = [invoice for invoice in invoices if invoice.currency == chosen]

    items = {
        subscription.id: {
            item.price.id: item.id for item in _pages(subscription["items"])
        }
        for subscription in subscriptions
    }  # fmt: skip
    invoice_rows, line_rows, unmatched = [], [], 0
    for invoice in invoices:
        invoice_rows.append(_invoice_row(invoice.to_dict()))
        for line in _pages(invoice.lines):
            row = _line_row(line.to_dict(), invoice.id, items)
            unmatched += bool(row["subscription_id"] and not row["subscription_item_id"])
            line_rows.append(row)

    price_ids = {row["price_id"] for row in line_rows if row["price_id"]}
    prices = [_price(client, price_id) for price_id in sorted(price_ids)]

    # A test clock can be ahead of today. Measure up to the furthest one.
    as_of = now or datetime.now(UTC).replace(tzinfo=None, microsecond=0)
    as_of = max([as_of, *(_time(clock.frozen_time) for clock in clocks)])
    exponent = 0 if chosen in ZERO_DECIMAL else 3 if chosen in THREE_DECIMAL else 2

    warnings = []
    if unmatched:
        warnings.append(f"{unmatched} invoice lines had no matching subscription item.")
    skipped = [
        price["id"] for price in prices if price["interval"] and price["unit_amount"] is None
    ]
    if skipped:
        warnings.append(f"Prorations on tiered prices are not counted: {', '.join(skipped)}.")

    data = {
        "accounts": [
            {
                "name": "Stripe test account",
                "source": "stripe_test",
                "currency": chosen,
                "minor_units": 10**exponent,
                "as_of": as_of,
            }
        ],
        "customers": [_customer_row(customer) for customer in customers],
        "prices": prices,
        "subscriptions": [_subscription_row(sub.to_dict()) for sub in subscriptions],
        "invoices": invoice_rows,
        "invoice_lines": line_rows,
    }
    return data, warnings


def _customers(client: stripe.StripeClient, clocks: list[Any]) -> Iterator[Any]:
    """Stripe leaves test clock customers out of the plain list, so ask for each clock too."""
    yield from client.v1.customers.list({"limit": PAGE}).auto_paging_iter()
    for clock in clocks:
        listing = client.v1.customers.list({"limit": PAGE, "test_clock": clock.id})
        yield from listing.auto_paging_iter()


def _subscriptions(client: stripe.StripeClient, clocks: list[Any]) -> Iterator[Any]:
    base: Row = {"limit": PAGE, "status": "all"}
    yield from client.v1.subscriptions.list(base).auto_paging_iter()
    for clock in clocks:
        yield from client.v1.subscriptions.list({**base, "test_clock": clock.id}).auto_paging_iter()


def _invoices(
    client: stripe.StripeClient, customers: list[Any], clocks: list[Any]
) -> Iterator[Any]:
    yield from client.v1.invoices.list({"limit": PAGE}).auto_paging_iter()
    for customer in customers:
        if clocks and customer.get("test_clock"):
            listing = client.v1.invoices.list({"limit": PAGE, "customer": customer["id"]})
            yield from listing.auto_paging_iter()


def _pick_currency(invoices: list[Any], wanted: str | None) -> str:
    """Adding up different currencies gives a meaningless total, so report one at a time."""
    found = Counter(invoice.currency for invoice in invoices)
    if not found:
        raise ImportRefused("This Stripe account has no invoices yet.")
    if wanted:
        if wanted.lower() not in found:
            raise ImportRefused(f"No invoices in {wanted}. Found: {', '.join(sorted(found))}.")
        return wanted.lower()
    if len(found) > 1:
        raise ImportRefused(
            f"Found invoices in {', '.join(sorted(found))}. Choose one with --currency."
        )
    return next(iter(found))


def _customer_row(customer: Row) -> Row:
    address = customer.get("address") or {}
    return {
        "id": customer["id"],
        "name": customer.get("name"),
        "email": customer.get("email"),
        "country": address.get("country"),
        "created": _time(customer["created"]),
    }


def _subscription_row(subscription: Row) -> Row:
    return {
        "id": subscription["id"],
        "customer_id": _id(subscription["customer"]),
        "status": subscription["status"],
        "start_date": _time(subscription["start_date"]),
        "trial_end": _time(subscription.get("trial_end")),
        "cancel_at": _time(subscription.get("cancel_at")),
        "canceled_at": _time(subscription.get("canceled_at")),
        "ended_at": _time(subscription.get("ended_at")),
    }


def _invoice_row(invoice: Row) -> Row:
    return {
        "id": invoice["id"],
        "customer_id": _id(invoice["customer"]),
        "status": invoice["status"] or "draft",
        "created": _time(invoice["created"]),
        "paid_at": _time(invoice["status_transitions"].get("paid_at")),
        "amount_due": invoice["amount_due"],
        "amount_paid": invoice["amount_paid"],
        "attempt_count": invoice["attempt_count"],
    }


def _line_row(line: Row, invoice_id: str, items: dict[str, dict[str, str]]) -> Row:
    parent = line.get("parent") or {}
    details = parent.get("subscription_item_details") or parent.get("invoice_item_details") or {}
    subscription_id = _id(details.get("subscription"))
    price_details = (line.get("pricing") or {}).get("price_details") or {}
    price_id = _id(price_details.get("price"))
    item_id = details.get("subscription_item")
    if subscription_id and not item_id:
        # Some prorations name only the subscription. Use its item when there is one
        # candidate, or the item with the same price.
        known = items.get(subscription_id, {})
        item_id = next(iter(known.values())) if len(known) == 1 else known.get(price_id)
    return {
        "id": line["id"],
        "invoice_id": invoice_id,
        "subscription_id": subscription_id,
        "subscription_item_id": item_id,
        "price_id": price_id,
        "quantity": 1 if line.get("quantity") is None else line["quantity"],
        "amount": line["amount"],
        "discount_amount": sum(part["amount"] for part in line.get("discount_amounts") or []),
        "proration": bool(details.get("proration")),
        "period_start": _time(line["period"]["start"]),
        "period_end": _time(line["period"]["end"]),
    }


def _price(client: stripe.StripeClient, price_id: str) -> Row:
    price = client.v1.prices.retrieve(price_id, {"expand": ["product"]}).to_dict()
    recurring = price.get("recurring") or {}
    return {
        "id": price["id"],
        "product_name": price.get("nickname") or price["product"].get("name"),
        "unit_amount": price.get("unit_amount_decimal"),
        "interval": recurring.get("interval"),
        "interval_count": recurring.get("interval_count"),
        "usage_type": recurring.get("usage_type"),
    }


def _pages(listing: Any) -> Iterator[Any]:
    """Nested lists arrive with the first few entries. Fetch the rest."""
    return listing.auto_paging_iter()


def _id(value: Any) -> str | None:
    return value if value is None or isinstance(value, str) else value["id"]


def _time(value: int | None) -> datetime | None:
    return None if value is None else datetime.fromtimestamp(value, UTC).replace(tzinfo=None)
