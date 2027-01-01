"""Run the dbt project against a warehouse file."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from recurve.warehouse import ROOT

DBT_PROJECT = ROOT / "dbt"


class BuildFailed(RuntimeError):
    """A model or a data test failed."""


def build(path: Path) -> None:
    """Build every model and run every data test."""
    dbt = Path(sys.executable).with_name("dbt")
    command = [dbt, "build", "--project-dir", DBT_PROJECT, "--profiles-dir", DBT_PROJECT]
    result = subprocess.run(
        [str(part) for part in command],
        env={**os.environ, "RECURVE_WAREHOUSE": str(path)},
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise BuildFailed(result.stdout + result.stderr)
