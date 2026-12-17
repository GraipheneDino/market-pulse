"""End-to-end Phase 3 build on the synthetic fixture: outputs, views, splits, determinism."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import polars as pl
import pytest

from marketpulse.datasets import fixtures as fx
from marketpulse.datasets.contracts import ContractError, Phase3Inputs
from marketpulse.datasets.pipeline import BuildResult, build_all
from marketpulse.datasets.splits import SplitNotFinal, require_final


def _inputs() -> Phase3Inputs:
    return Phase3Inputs.checked(fx.bars(), fx.security_master(), fx.news(), fx.coverage())


@pytest.fixture(scope="module")
def build(tmp_path_factory: pytest.TempPathFactory) -> BuildResult:
    return build_all(_inputs(), tmp_path_factory.mktemp("b1"), "fixture-dsv1", "fixture")


def test_contract_rejects_missing_column() -> None:
    with pytest.raises(ContractError):
        Phase3Inputs.checked(fx.bars().drop("adjustment_verified"), fx.security_master(), fx.news(), fx.coverage())


def test_all_views_written(build: BuildResult) -> None:
    names = set(build.views)
    for fam in ("range_continuous", "gap_continuous", "range_event", "gap_event"):
        assert f"{fam}/market_only" in names
        for v in ("verified_observed_time", "verified_publication_time_proxy", "date_only_lagged"):
            assert f"{fam}/news_only/{v}" in names and f"{fam}/market_news/{v}" in names
    for name in names:
        assert (build.out_dir / "datasets" / f"{name}.parquet").is_file()


def test_news_variants_never_mixed(build: BuildResult) -> None:
    v = build.views["range_continuous/market_news/verified_observed_time"]
    assert not any(c.startswith(("news_pubt_", "news_dlag_")) for c in v.columns)
    assert any(c.startswith("news_obs_") for c in v.columns)


def test_news_views_subset_of_market_only_and_common_manifest(build: BuildResult) -> None:
    mo = set(build.views["gap_continuous/market_only"]["sample_id"])
    mn = set(build.views["gap_continuous/market_news/verified_publication_time_proxy"]["sample_id"])
    no = set(build.views["gap_continuous/news_only/verified_publication_time_proxy"]["sample_id"])
    assert mn <= mo and mn == no and 0 < len(mn) < len(mo)
    common = pl.read_csv(build.out_dir / "reports" / "common_sample_manifest.csv")
    c = set(common.filter((pl.col("family") == "gap_continuous")
                          & (pl.col("news_variant") == "verified_publication_time_proxy"))["sample_id"])
    assert c == mn


def test_eligible_rows_have_labels(build: BuildResult) -> None:
    assert build.views["range_event/market_only"]["y_range_event"].null_count() == 0
    assert build.views["gap_continuous/market_only"]["y_gap_abs_log"].null_count() == 0
    assert "SEC-C" not in set(build.views["range_event/market_only"]["security_id"])  # insufficient history


def test_exclusion_report_accounts_for_every_sample(build: BuildResult) -> None:
    ex = pl.read_csv(build.out_dir / "reports" / "exclusions.csv")
    n = build.manifest["content"]["row_counts"]["samples"]
    for fam in ("range_continuous", "gap_continuous", "range_event", "gap_event"):
        assert ex.filter((pl.col("family") == fam) & (pl.col("view") == "market_only"))["len"].sum() == n
    reasons = set(ex["exclusion_reason"].to_list())
    assert {"target_bar_missing", "insufficient_history", "gap_basis_break", "origin_zero_volume"} <= reasons


def test_split_frozen_and_one_partition_per_session(build: BuildResult) -> None:
    # configs/splits/split_v1.yaml is fully ACCEPTED since D-015 (2026-12-16)
    m = json.loads((build.out_dir / "reports" / "split_manifest.json").read_text())
    assert m["status"] == "FINAL"
    require_final(m)
    s = pl.read_parquet(build.out_dir / "labels" / "samples_labels.parquet")
    assert s.group_by("target_session").agg(pl.col("partition").n_unique())["partition"].max() == 1
    # fixture targets span 2021-06..2023-04: calibration, the 2021-12-31 embargo, and test
    assert set(s["partition"].unique()) == {"calibration", "test", "unassigned_unfrozen"}
    emb = s.filter(pl.col("partition") == "unassigned_unfrozen")["target_session"].unique().to_list()
    assert all(str(d) in ("2021-12-31",) or str(d) > "2023-12-28" for d in emb)
    t = s.filter(pl.col("partition") == "test")["target_session"]
    assert str(t.min()) >= "2022-01-03" and str(t.max()) <= "2023-12-28"


def test_unfrozen_split_can_never_be_reported_final() -> None:
    from marketpulse.datasets.splits import assign_partition, split_manifest
    cfg = {"id": "x", "version": 1, "unassigned_label": "unassigned_unfrozen",
           "boundaries": {"test": {"start": "2022-01-03", "end": "2023-12-28", "status": "ACCEPTED"},
                          "train": {"start": None, "end": None, "status": "UNFROZEN"}}}
    df = assign_partition(pl.DataFrame({"target_session": [date(2021, 5, 3), date(2022, 5, 3)]}), cfg)
    m = split_manifest(df, cfg, "sha")
    assert m["status"] == "PARTIALLY_FROZEN"
    with pytest.raises(SplitNotFinal):
        require_final(m)


def test_label_summary_excludes_test_partition(build: BuildResult) -> None:
    ls = pl.read_csv(build.out_dir / "reports" / "label_summary_non_test.csv")
    s = pl.read_parquet(build.out_dir / "labels" / "samples_labels.parquet")
    non_test = s.filter((pl.col("partition") != "test") & pl.col("y_range_log").is_not_null()).height
    assert ls.filter(pl.col("family") == "range_continuous")["eligible_non_test"][0] == non_test


def test_no_article_text_in_outputs(build: BuildResult) -> None:
    a = pl.read_parquet(build.out_dir / "news" / "articles_assigned.parquet")
    assert "title" not in a.columns and "article_text" not in a.columns


def test_rebuild_is_deterministic(build: BuildResult, tmp_path: Path) -> None:
    again = build_all(_inputs(), tmp_path, "fixture-dsv1", "fixture")
    assert again.manifest["content_sha256"] == build.manifest["content_sha256"]
    assert again.manifest["content"]["output_logical_hashes"] == build.manifest["content"]["output_logical_hashes"]
