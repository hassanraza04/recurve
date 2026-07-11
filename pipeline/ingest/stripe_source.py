"""Future Stripe to raw warehouse ingest via dlt. One tenant per run.

The resources below name what a future test-mode Stripe ingest should pull and
how it should be keyed. The hosted demo does not accept Stripe secrets.
Two invariants are load-bearing:

  1. tenant_id is stamped on EVERY row, by us, before it lands. The warehouse is
     multi-tenant; a row without a tenant is a bug a dbt test will catch.
  2. Loads are idempotent. Merge on the natural Stripe id (+ tenant_id) so a
     re-run updates in place instead of duplicating.
"""

from __future__ import annotations

import dlt

# The Stripe objects we need to reconstruct MRR, movement, retention and churn.
STRIPE_RESOURCES = (
    "customers",
    "subscriptions",
    "subscription_items",
    "invoices",
    "prices",
)


@dlt.source(name="stripe_raw")
def stripe_source(tenant_id: str, restricted_key: str):
    """Yield one dlt resource per Stripe object, each stamped with tenant_id.

    TODO: pull from Stripe test mode with the tenant's restricted key,
    page through results, add incremental cursors on `created`, and merge on
    (tenant_id, id).
    """
    raise NotImplementedError("Stripe test-mode extraction is future work")


def run_ingest(tenant_id: str, restricted_key: str, destination: str = "duckdb") -> None:
    """Entry point the API/Dagster will call to ingest one tenant.

    TODO: build the dlt pipeline, set the destination, run the source, and
    record the run in ingest_runs.
    """
    raise NotImplementedError("Stripe test-mode ingest is future work")
