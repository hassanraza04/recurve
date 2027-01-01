"""The importer against sample responses in the shape of Stripe's API.

The fake server answers the same requests the importer makes, including
pagination and the separate lists for test clocks.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit

import pytest
import stripe

from recurve.metrics import Metrics
from recurve.stripe_import import ImportRefused, fetch, make_client
from recurve.transform import build
from recurve.warehouse import load_raw

NOW = datetime(2026, 3, 20)


def ts(*parts: int) -> int:
    return int(datetime(*parts, tzinfo=UTC).timestamp())


def price(key: str, name: str, amount: int, interval: str = "month", **recurring: Any) -> dict:
    return {
        "id": key,
        "object": "price",
        "currency": "usd",
        "nickname": None,
        "product": {"id": f"prod_{key}", "object": "product", "name": name},
        "recurring": {
            "interval": interval,
            "interval_count": 1,
            "usage_type": "licensed",
            **recurring,
        },
        "unit_amount": amount,
        "unit_amount_decimal": str(amount),
    }


def customer(key: str, **extra: Any) -> dict:
    return {
        "id": key,
        "object": "customer",
        "name": key.title(),
        "email": None,
        "address": {"country": "GB"},
        "created": ts(2026, 1, 1),
        "test_clock": None,
        **extra,
    }


def subscription(key: str, owner: str, price_id: str, **extra: Any) -> dict:
    return {
        "id": key,
        "object": "subscription",
        "customer": owner,
        "status": "active",
        "start_date": ts(2026, 1, 5),
        "trial_end": None,
        "cancel_at": None,
        "canceled_at": None,
        "ended_at": None,
        "items": listing(
            [{"id": f"si_{key}", "object": "subscription_item", "price": {"id": price_id}}],
            "/v1/subscription_items",
        ),
        **extra,
    }


def line(key: str, sub: str, price_id: str, amount: int, start: int, end: int, **extra: Any):
    return {
        "id": key,
        "object": "line_item",
        "amount": amount,
        "quantity": 1,
        "discount_amounts": [],
        "parent": {
            "type": "subscription_item_details",
            "subscription_item_details": {
                "subscription": sub,
                "subscription_item": f"si_{sub}",
                "proration": False,
            },
        },
        "pricing": {"type": "price_details", "price_details": {"price": price_id}},
        "period": {"start": start, "end": end},
        **extra,
    }


def invoice(
    key: str, owner: str, created: int, lines: list[dict], more_lines: bool = False, **extra: Any
) -> dict:
    total = sum(item["amount"] for item in lines)
    return {
        "id": key,
        "object": "invoice",
        "customer": owner,
        "currency": "usd",
        "status": "paid",
        "created": created,
        "status_transitions": {"paid_at": created},
        "amount_due": total,
        "amount_paid": total,
        "attempt_count": 1,
        "lines": listing(lines, f"/v1/invoices/{key}/lines", more_lines),
        **extra,
    }


def listing(data: list[dict], url: str, has_more: bool = False) -> dict:
    return {"object": "list", "data": data, "has_more": has_more, "url": url}


class FakeStripe(stripe.HTTPClient):
    """Answers list and retrieve calls from memory, one entry per page."""

    name = "fake"

    def __init__(self, **objects: list[dict]) -> None:
        super().__init__()
        self.objects = objects
        self.calls: list[tuple[str, str]] = []

    def request(self, method, url, headers, post_data=None, *, _usage=None):
        parts = urlsplit(url)
        query = dict(parse_qsl(parts.query))
        self.calls.append((method, parts.path))
        body = self._answer(parts.path, query)
        return json.dumps(body), 200, {"request-id": "req_test"}

    def close(self) -> None:
        pass

    def _answer(self, path: str, query: dict[str, str]) -> dict:
        name = path.removeprefix("/v1/").removeprefix("test_helpers/")
        if name.startswith("prices/"):
            return next(p for p in self.objects["prices"] if p["id"] == name.split("/")[1])
        if name.endswith("/lines"):
            found = self.objects["more_lines"]
        else:
            found = self.objects.get(name, [])
            clock = query.get("test_clock")
            if name == "customers":
                found = [c for c in found if c["test_clock"] == clock]
            if name in ("subscriptions", "invoices") and "customer" not in query:
                found = [row for row in found if row.get("test_clock") == clock]
            if "customer" in query:
                found = [row for row in found if row["customer"] == query["customer"]]
        after = query.get("starting_after")
        ids = [row["id"] for row in found]
        start = ids.index(after) + 1 if after in ids else 0
        return listing(found[start : start + 1], path, has_more=start + 1 < len(found))


@pytest.fixture()
def server() -> FakeStripe:
    jan, feb, mar, apr = (ts(2026, month, 5) for month in (1, 2, 3, 4))
    upgrade = ts(2026, 2, 20)
    return FakeStripe(
        customers=[
            customer("cus_plain"),
            customer("cus_second"),
            customer("cus_clock", test_clock="clock_1"),
        ],
        prices=[
            price("price_basic", "Basic", 5000),
            price("price_plus", "Plus", 20000),
            price("price_year", "Yearly", 120000, "year"),
            price("price_usage", "Messages", 10, usage_type="metered"),
        ],
        subscriptions=[
            subscription("sub_plain", "cus_plain", "price_plus"),
            subscription("sub_second", "cus_second", "price_basic"),
            subscription("sub_clock", "cus_clock", "price_year", test_clock="clock_1"),
        ],
        invoices=[
            invoice(
                "in_1", "cus_plain", jan, [line("il_1", "sub_plain", "price_basic", 5000, jan, feb)]
            ),
            # The February invoice has more lines than fit in the first page.
            invoice(
                "in_2",
                "cus_plain",
                feb,
                [line("il_2", "sub_plain", "price_basic", 5000, feb, mar)],
                more_lines=True,
            ),
            # An upgrade billed through an invoice item, which names no subscription item.
            invoice(
                "in_3",
                "cus_plain",
                upgrade,
                [
                    line(
                        "il_3",
                        "sub_plain",
                        "price_plus",
                        9286,
                        upgrade,
                        mar,
                        parent={
                            "type": "invoice_item_details",
                            "invoice_item_details": {
                                "subscription": "sub_plain",
                                "proration": True,
                            },
                        },
                    )
                ],
            ),
            invoice(
                "in_4", "cus_plain", mar, [line("il_4", "sub_plain", "price_plus", 20000, mar, apr)]
            ),
            invoice(
                "in_5",
                "cus_second",
                mar,
                [
                    line(
                        "il_5",
                        "sub_second",
                        "price_basic",
                        5000,
                        mar,
                        apr,
                        discount_amounts=[{"amount": 1000, "discount": "di_1"}],
                    )
                ],
            ),
            invoice(
                "in_6",
                "cus_clock",
                ts(2026, 1, 1),
                [line("il_6", "sub_clock", "price_year", 120000, ts(2026, 1, 1), ts(2027, 1, 1))],
                test_clock="clock_1",
            ),
        ],
        more_lines=[
            line("il_2", "sub_plain", "price_basic", 5000, feb, mar),
            line("il_2b", "sub_plain", "price_usage", 340, feb, mar),
        ],
        test_clocks=[
            {
                "id": "clock_1",
                "object": "test_helpers.test_clock",
                "frozen_time": ts(2026, 4, 2),
            }
        ],
    )


def run(server: FakeStripe, **options: Any) -> tuple[dict, list[str]]:
    return fetch(make_client("sk_test_123", server), now=NOW, **options)


@pytest.mark.parametrize("key", ["", "sk_live_123", "rk_live_123", "pk_test_123"])
def test_only_test_keys_are_accepted(key: str) -> None:
    with pytest.raises(ImportRefused):
        make_client(key)


def test_reads_every_page_and_every_clock(server: FakeStripe) -> None:
    data, warnings = run(server)
    assert {row["id"] for row in data["customers"]} == {"cus_plain", "cus_second", "cus_clock"}
    assert len(data["subscriptions"]) == 3
    assert [row["id"] for row in data["invoices"]] == [f"in_{n}" for n in range(1, 7)]
    assert "il_2b" in {row["id"] for row in data["invoice_lines"]}
    assert warnings == []


def test_only_reads(server: FakeStripe) -> None:
    run(server)
    assert {method for method, _ in server.calls} == {"get"}


def test_measures_up_to_the_furthest_clock(server: FakeStripe) -> None:
    data, _ = run(server)
    assert data["accounts"][0]["as_of"] == datetime(2026, 4, 2)


def test_several_currencies_need_a_choice(server: FakeStripe) -> None:
    server.objects["invoices"][4]["currency"] = "eur"
    with pytest.raises(ImportRefused, match="eur, usd"):
        run(server)
    data, _ = run(server, currency="EUR")
    assert [row["id"] for row in data["invoices"]] == ["in_5"]


def test_empty_account(server: FakeStripe) -> None:
    server.objects["invoices"] = []
    with pytest.raises(ImportRefused, match="no invoices"):
        run(server)


def test_imported_data_builds_the_right_mrr(server: FakeStripe, tmp_path: Path) -> None:
    data, _ = run(server)
    path = tmp_path / "stripe.duckdb"
    load_raw(path, "stripe", data)
    build(path)
    months = {row["month"][:7]: row["ending_mrr"] for row in Metrics(path).revenue("stripe")}
    # Basic 50 and yearly 100. The upgrade to Plus adds 150, and the metered line adds
    # nothing. In March the second customer joins at 50 less 10.
    assert months == {"2026-01": 150, "2026-02": 300, "2026-03": 340, "2026-04": 340}
