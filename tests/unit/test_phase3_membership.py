"""D-045: membership restricts samples; history outside membership still feeds features."""

from __future__ import annotations

from datetime import date

import polars as pl
import pytest

from marketpulse.core.calendar import session_table
from marketpulse.core.config import load_config
from marketpulse.datasets import fixtures as fx
from marketpulse.datasets.contracts import ContractError, Phase3Inputs
from marketpulse.datasets.samples import build_samples
from marketpulse.features.market import market_features
from marketpulse.labels.targets import prepare_bars

MEM = pl.DataFrame({"security_id": ["SEC-A"], "start_date": [date(2022, 9, 1)], "end_date": [date(2022, 12, 30)]})


def test_membership_restricts_origins_only() -> None:
    sessions = session_table(fx.START, fx.END)
    prepared, _ = prepare_bars(fx.bars(), sessions)
    full = build_samples(prepared, sessions, fx.security_master(), "t", "d")
    sub = build_samples(prepared, sessions, fx.security_master(), "t", "d", MEM)
    assert set(sub["security_id"]) == {"SEC-A"}
    assert sub["forecast_origin_session"].min() >= date(2022, 9, 1)
    assert sub["forecast_origin_session"].max() <= date(2022, 12, 30)
    # same sample ids as the unrestricted build for those origins (identity unaffected)
    ref = full.filter((pl.col("security_id") == "SEC-A")
                      & pl.col("forecast_origin_session").is_between(date(2022, 9, 1), date(2022, 12, 30)))
    assert sorted(sub["sample_id"]) == sorted(ref["sample_id"])
    # features at the first member origin still use pre-membership history (252-window available)
    feats = market_features(prepared, load_config("configs/features/market_v1.yaml").data)
    first = feats.filter((pl.col("security_id") == "SEC-A") & (pl.col("session_date") == sub["forecast_origin_session"].min()))
    assert first["range_log_mean_252"][0] is not None


def test_membership_contract() -> None:
    bad = MEM.with_columns(end_date=pl.lit(date(2022, 1, 1)))
    with pytest.raises(ContractError):
        Phase3Inputs.checked(fx.bars(), fx.security_master(), fx.news(), fx.coverage(), bad)
    with pytest.raises(ContractError):
        Phase3Inputs.checked(fx.bars(), fx.security_master(), fx.news(), fx.coverage(), MEM.drop("end_date"))
