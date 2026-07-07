"""Dagster definitions for the local Recurve demo pipeline."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from dagster import (
    AssetExecutionContext,
    Definitions,
    DynamicPartitionsDefinition,
    asset,
)

DEMO_TENANT_ID = "demo"
tenant_partitions = DynamicPartitionsDefinition(name="tenant")


@asset(partitions_def=tenant_partitions, group_name="ingest")
def stripe_raw(context: AssetExecutionContext) -> None:
    tenant_id = context.partition_key
    if tenant_id != DEMO_TENANT_ID:
        raise ValueError("Only the demo tenant is implemented for local pipeline runs.")

    _ensure_repo_on_path()
    from pipeline.ingest.seed_billing import write_demo_duckdb

    write_demo_duckdb(_warehouse_path())


@asset(
    partitions_def=tenant_partitions,
    group_name="transform",
    deps=[stripe_raw],
)
def dbt_marts(context: AssetExecutionContext) -> None:
    tenant_id = context.partition_key
    if tenant_id != DEMO_TENANT_ID:
        raise ValueError("Only the demo tenant is implemented for local pipeline runs.")

    project_dir = _repo_root() / "pipeline" / "transform" / "recurve"
    subprocess.run(
        [
            "dbt",
            "build",
            "--project-dir",
            str(project_dir),
            "--profiles-dir",
            str(project_dir),
        ],
        check=True,
        env={**os.environ, "RECURVE_WAREHOUSE_PATH": _warehouse_path()},
    )


@asset(
    partitions_def=tenant_partitions,
    group_name="ml",
    deps=[dbt_marts],
)
def churn_scores(context: AssetExecutionContext) -> None:
    tenant_id = context.partition_key
    if tenant_id != DEMO_TENANT_ID:
        raise ValueError("Only the demo tenant is implemented for local pipeline runs.")
    context.log.info("Risk scores are built by mart_risk_scores in the v1 heuristic path.")


defs = Definitions(assets=[stripe_raw, dbt_marts, churn_scores])


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _warehouse_path() -> str:
    return os.environ.get("RECURVE_WAREHOUSE_PATH", "data/local/recurve.duckdb")


def _ensure_repo_on_path() -> None:
    repo_root = str(_repo_root())
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)
