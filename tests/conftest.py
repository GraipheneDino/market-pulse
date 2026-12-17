"""Session fixtures for the Phase 8a serving/API/UI tests (synthetic fixture stores only)."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(TESTS.parent / "app"))


@pytest.fixture(scope="session")
def fixture_runs(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    from serving_support import build_runs

    return build_runs(tmp_path_factory.mktemp("serving_runs"))


@pytest.fixture(scope="session")
def fixture_store(fixture_runs: tuple[Path, Path], tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Store built with the build filter at FIXTURE_VISIBLE (2022-12-30)."""
    from serving_support import FIXTURE_VISIBLE, build_fixture_store

    return build_fixture_store(*fixture_runs, tmp_path_factory.mktemp("store"), FIXTURE_VISIBLE)


@pytest.fixture(scope="session")
def leaky_store(fixture_runs: tuple[Path, Path], tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Data on disk through 2023-12-31, manifest says 2022-12-30: only the query-layer guard stands in the way."""
    from serving_support import FIXTURE_VISIBLE, build_fixture_store

    return build_fixture_store(*fixture_runs, tmp_path_factory.mktemp("leaky"), date(2023, 12, 31), FIXTURE_VISIBLE)
