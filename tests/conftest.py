from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from recurve import demo
from recurve.metrics import Metrics
from recurve.transform import build
from recurve.warehouse import load_raw
from tests.example import ACCOUNT_ID, example_data


@pytest.fixture(scope="session")
def warehouse(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The demo company and the hand-worked example, side by side in one file."""
    path = tmp_path_factory.mktemp("warehouse") / "test.duckdb"
    load_raw(path, demo.ACCOUNT_ID, demo.build_demo())
    load_raw(path, ACCOUNT_ID, example_data(as_of=datetime(2025, 2, 10, 12)))
    build(path)
    return path


@pytest.fixture(scope="session")
def metrics(warehouse: Path) -> Metrics:
    return Metrics(warehouse)
