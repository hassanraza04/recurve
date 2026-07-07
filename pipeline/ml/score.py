"""Future trained churn scorer.

v1 scores account risk in dbt with `mart_risk_scores`. This module is reserved
for a future model artifact and per-tenant scoring job.
"""

from __future__ import annotations


def score_tenant(tenant_id: str) -> None:
    """Load a future model and score the tenant's active accounts.

    TODO: predict probabilities, derive risk bands, attach top features, and
    upsert model scores into the warehouse.
    """
    raise NotImplementedError(f"trained churn scoring is future work for {tenant_id}")
