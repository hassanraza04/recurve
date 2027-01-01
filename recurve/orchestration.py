"""Dagster assets for keeping a Stripe test account up to date.

Start it with `uv run --extra dagster dagster dev -m recurve.orchestration`.
"""

import os

from dagster import AssetExecutionContext, Definitions, ScheduleDefinition, asset, define_asset_job

from recurve.cli import STRIPE_ACCOUNT
from recurve.stripe_import import fetch, make_client
from recurve.transform import build
from recurve.warehouse import load_raw, warehouse_path


@asset
def raw_billing(context: AssetExecutionContext) -> None:
    """Customers, prices, subscriptions and invoices, as Stripe sends them."""
    client = make_client(os.environ.get("STRIPE_API_KEY", ""))
    data, warnings = fetch(client, os.environ.get("RECURVE_CURRENCY"))
    for warning in warnings:
        context.log.warning(warning)
    context.add_output_metadata(load_raw(warehouse_path(), STRIPE_ACCOUNT, data))


@asset(deps=[raw_billing])
def metrics() -> None:
    """Every dbt model, with its data tests."""
    build(warehouse_path())


refresh = define_asset_job("refresh", selection=[raw_billing, metrics])

defs = Definitions(
    assets=[raw_billing, metrics],
    jobs=[refresh],
    schedules=[ScheduleDefinition(job=refresh, cron_schedule="0 6 * * *")],
)
