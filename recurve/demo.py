"""A made-up software company with three and a half years of billing history.

Each customer is simulated on its own: signup, trial, renewals, plan changes,
failed payments and cancellations. The output has the same shape as a Stripe
import, so the models can't tell them apart. Same seed, same data.
"""

from __future__ import annotations

import random
from calendar import monthrange
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

ACCOUNT_ID = "demo"
AS_OF = datetime(2026, 12, 31, 23, 59, 59)
FIRST_MONTH = datetime(2023, 7, 1)
MONTHS = 42
SEED = 20

PLANS = ["starter", "growth", "scale"]
MONTHLY_PRICE = {"starter": 7900, "growth": 24900, "scale": 69900}
COUNTRIES = ["US", "US", "US", "US", "GB", "GB", "CA", "CA", "DE", "AU", "NL", "IE"]

ANNUAL_SHARE = {"starter": 0.15, "growth": 0.3, "scale": 0.5}

# Chance of cancelling at a renewal. Annual customers only decide once a year.
MONTHLY_CHURN = {"starter": 0.034, "growth": 0.018, "scale": 0.010}
ANNUAL_CHURN = {"starter": 0.24, "growth": 0.14, "scale": 0.08}

FIRST_WORDS = """
Alder Amber Anchor Arbor Ashdown Aster Bayside Bellwether Birch Blackwood Bluebell Bramble
Brightwater Calder Canopy Cedar Chestnut Cinder Clearbrook Clover Copper Coral Cypress Dovetail
Driftwood Eastgate Elmfield Ember Fairview Fennel Fernhill Foxglove Garnet Glenwood Goldfinch
Granite Hawthorn Hazel Heron Highland Hollis Ironbridge Ivy Juniper Kestrel Kingfisher Lakeside
Larch Lantern Linden Magnolia Maple Marlow Meadow Millstone Mosswood Northgate Oakhurst Orchard
Osprey Pebble Pinecrest Plum Quarry Redwood Ridgeline Rosemary Rowan Saffron Sandpiper Sorrel
Sparrow Stonebridge Sycamore Tamarack Thistle Thornbury Tidewell Umber Verbena Walnut Waverley
Westbrook Whitcombe Wildflower Willow Windmill Wren Yarrow
""".split()
SECOND_WORDS = """
Dental Physio Yoga Bakery Coffee Interiors Architects Veterinary Fitness Cycles Outdoor Studio
Optical Pilates Tutors Plumbing Electric Landscaping Catering Books Ceramics Salon Clinic Legal
Accounting Travel Florists Pharmacy Brewing Joinery
""".split()


@dataclass
class Plan:
    tier: str
    interval: str
    quantity: int

    @property
    def price_id(self) -> str:
        return f"price_demo_{self.tier}_{self.interval}"

    @property
    def months(self) -> int:
        return 12 if self.interval == "year" else 1

    @property
    def amount(self) -> int:
        return unit_amount(self.tier, self.interval) * self.quantity


@dataclass
class Tables:
    customers: list[dict[str, Any]] = field(default_factory=list)
    subscriptions: list[dict[str, Any]] = field(default_factory=list)
    invoices: list[dict[str, Any]] = field(default_factory=list)
    invoice_lines: list[dict[str, Any]] = field(default_factory=list)


def unit_amount(tier: str, interval: str) -> int:
    """Annual plans cost ten months instead of twelve."""
    return MONTHLY_PRICE[tier] * (10 if interval == "year" else 1)


def add_months(value: datetime, months: int) -> datetime:
    index = value.year * 12 + value.month - 1 + months
    year, month = divmod(index, 12)
    day = min(value.day, monthrange(year, month + 1)[1])
    return value.replace(year=year, month=month + 1, day=day)


def build_demo() -> dict[str, list[dict[str, Any]]]:
    rng = random.Random(SEED)
    names = [f"{first} {second}" for first in FIRST_WORDS for second in SECOND_WORDS]
    rng.shuffle(names)

    tables = Tables()
    number = 0
    for index in range(MONTHS):
        month = add_months(FIRST_MONTH, index)
        seasonal = {1: 1.35, 9: 1.25, 8: 0.75, 12: 0.65}.get(month.month, 1.0)
        signups = round((4 + index * 0.2) * seasonal * rng.uniform(0.75, 1.25))
        for _ in range(signups):
            number += 1
            day = rng.randint(1, monthrange(month.year, month.month)[1])
            signup = month.replace(day=day, hour=rng.randint(7, 21), minute=rng.randint(0, 59))
            _Customer(number, names[number], signup, tables).run()

    return {
        "accounts": [
            {
                "name": "Demo company",
                "source": "demo",
                "currency": "usd",
                "minor_units": 100,
                "as_of": AS_OF,
            }
        ],
        "customers": tables.customers,
        "prices": [
            {
                "id": Plan(tier, interval, 1).price_id,
                "product_name": tier.title(),
                "unit_amount": unit_amount(tier, interval),
                "interval": interval,
                "interval_count": 1,
                "usage_type": "licensed",
            }
            for tier in PLANS
            for interval in ("month", "year")
        ],
        "subscriptions": tables.subscriptions,
        "invoices": tables.invoices,
        "invoice_lines": tables.invoice_lines,
    }


class _Customer:
    def __init__(self, number: int, name: str, signup: datetime, tables: Tables) -> None:
        self.rng = random.Random(f"{SEED}-{number}")
        self.key = f"{number:04d}"
        self.id = f"cus_demo_{self.key}"
        self.name = name
        self.signup = signup
        self.tables = tables
        self.invoice_count = 0
        self.subscription_count = 0
        # Some customers are a poor fit from the start and stay that way.
        self.restlessness = self.rng.choice([0.4, 0.7, 1.0, 1.0, 1.4, 2.4])
        self.pays_reliably = self.rng.random() > 0.2

    def run(self) -> None:
        rng = self.rng
        self.tables.customers.append(
            {
                "id": self.id,
                "name": self.name,
                "email": f"billing+{self.key}@example.com",
                "country": rng.choice(COUNTRIES),
                "created": self.signup,
            }
        )
        tier = rng.choices(PLANS, weights=[56, 34, 10])[0]
        interval = (
            "year"
            if rng.random() < {"starter": 0.15, "growth": 0.3, "scale": 0.5}[tier]
            else "month"
        )
        plan = Plan(tier, interval, rng.choice([1, 1, 2, 3]) if tier == "scale" else 1)

        start = self.signup
        trial_end = None
        if interval == "month" and rng.random() < 0.55:
            trial_end = start + timedelta(days=14)
        ended = self._subscribe(plan, start, trial_end)

        if ended and rng.random() < 0.16:
            back = ended + timedelta(days=rng.randint(40, 190))
            if back < AS_OF:
                self._subscribe(Plan(plan.tier, "month", plan.quantity), back, None)

    def _subscribe(
        self, plan: Plan, start: datetime, trial_end: datetime | None
    ) -> datetime | None:
        """Run one subscription to its end, or to the as-of date. Returns when it ended."""
        rng = self.rng
        self.subscription_count += 1
        sub_id = f"sub_demo_{self.key}_{self.subscription_count}"
        sub = {
            "id": sub_id,
            "customer_id": self.id,
            "status": "active",
            "start_date": start,
            "trial_end": trial_end,
            "cancel_at": None,
            "canceled_at": None,
            "ended_at": None,
        }
        self.tables.subscriptions.append(sub)
        percent_off = 20 if rng.random() < 0.14 else 0
        discount_until = add_months(start, 12)

        if trial_end:
            self._invoice(start, [self._line(sub_id, plan, start, trial_end, amount=0)], "paid")
            if trial_end > AS_OF:
                sub["status"] = "trialing"
                return None
            if rng.random() < 0.3:
                sub.update(status="canceled", canceled_at=trial_end, ended_at=trial_end)
                return trial_end

        anchor = trial_end or start
        elapsed = 0
        while True:
            period_start = add_months(anchor, elapsed)
            if period_start > AS_OF:
                return None
            elapsed += plan.months
            period_end = add_months(anchor, elapsed)
            off = percent_off if period_start < discount_until else 0
            line = self._line(sub_id, plan, period_start, period_end, percent_off=off)

            outcome = self._payment_outcome()
            gives_up = period_start + timedelta(days=21)
            if outcome == "lost" and gives_up <= AS_OF:
                self._invoice(period_start, [line], "uncollectible", attempts=4)
                sub.update(status="canceled", canceled_at=gives_up, ended_at=gives_up)
                return gives_up
            if outcome != "paid":
                recovered = period_start + timedelta(days=rng.randint(3, 12))
                if outcome == "late" and recovered <= AS_OF:
                    self._invoice(period_start, [line], "paid", paid_at=recovered, attempts=2)
                else:
                    self._invoice(period_start, [line], "open", attempts=2)
                    sub["status"] = "past_due"
            else:
                self._invoice(period_start, [line], "paid")

            if rng.random() < self._churn_chance(plan, elapsed):
                asked = period_start + (period_end - period_start) * rng.uniform(0.3, 0.95)
                asked = asked.replace(microsecond=0)
                if period_end <= AS_OF:
                    sub.update(status="canceled", canceled_at=asked, ended_at=period_end)
                    return period_end
                if asked <= AS_OF:
                    sub.update(canceled_at=asked, cancel_at=period_end)
                return None

            plan = self._maybe_change_plan(sub_id, plan, period_start, period_end, off)

    def _churn_chance(self, plan: Plan, elapsed: int) -> float:
        base = (ANNUAL_CHURN if plan.interval == "year" else MONTHLY_CHURN)[plan.tier]
        settled = 1.5 if elapsed <= 4 else 1.0 if elapsed <= 12 else 0.7
        return base * self.restlessness * (1.0 if plan.interval == "year" else settled)

    def _payment_outcome(self) -> str:
        chance = self.rng.random()
        if self.pays_reliably:
            return "late" if chance < 0.012 else "paid"
        return "lost" if chance < 0.02 else "late" if chance < 0.14 else "paid"

    def _maybe_change_plan(
        self, sub_id: str, plan: Plan, period_start: datetime, period_end: datetime, off: int
    ) -> Plan:
        """Upgrades apply mid-period with a proration. Downgrades wait for the renewal."""
        rng = self.rng
        rank = PLANS.index(plan.tier)
        scale = 5 if plan.interval == "year" else 1
        roll = rng.random()
        if roll < 0.021 * scale:
            if rank < 2:
                new = Plan(PLANS[rank + 1], plan.interval, 1)
            else:
                new = Plan(plan.tier, plan.interval, plan.quantity + 1)
            share = rng.uniform(0.2, 0.8)
            at = (period_start + (period_end - period_start) * share).replace(microsecond=0)
            if at <= AS_OF:
                left = (period_end - at) / (period_end - period_start)
                change = {"percent_off": off, "proration": True}
                credit, charge = round(-plan.amount * left), round(new.amount * left)
                lines = [
                    self._line(sub_id, plan, at, period_end, amount=credit, **change),
                    self._line(sub_id, new, at, period_end, amount=charge, **change),
                ]
                self._invoice(at, lines, "paid")
                return new
        elif roll < 0.032 * scale:
            if plan.quantity > 1:
                return Plan(plan.tier, plan.interval, plan.quantity - 1)
            if rank > 0:
                return Plan(PLANS[rank - 1], plan.interval, 1)
        return plan

    def _line(
        self,
        sub_id: str,
        plan: Plan,
        start: datetime,
        end: datetime,
        *,
        amount: int | None = None,
        percent_off: int = 0,
        proration: bool = False,
    ) -> dict[str, Any]:
        gross = plan.amount if amount is None else amount
        return {
            "subscription_id": sub_id,
            "subscription_item_id": sub_id.replace("sub_", "si_"),
            "price_id": plan.price_id,
            "quantity": plan.quantity,
            "amount": gross,
            "discount_amount": round(gross * percent_off / 100),
            "proration": proration,
            "period_start": start,
            "period_end": end,
        }

    def _invoice(
        self,
        created: datetime,
        lines: list[dict[str, Any]],
        status: str,
        *,
        paid_at: datetime | None = None,
        attempts: int = 1,
    ) -> None:
        self.invoice_count += 1
        invoice_id = f"in_demo_{self.key}_{self.invoice_count:03d}"
        due = max(0, sum(line["amount"] - line["discount_amount"] for line in lines))
        self.tables.invoices.append(
            {
                "id": invoice_id,
                "customer_id": self.id,
                "status": status,
                "created": created,
                "paid_at": (paid_at or created) if status == "paid" else None,
                "amount_due": due,
                "amount_paid": due if status == "paid" else 0,
                "attempt_count": attempts,
            }
        )
        for index, line in enumerate(lines, start=1):
            self.tables.invoice_lines.append(
                {
                    "id": f"il_demo_{self.key}_{self.invoice_count:03d}_{index}",
                    "invoice_id": invoice_id,
                }
                | line
            )
