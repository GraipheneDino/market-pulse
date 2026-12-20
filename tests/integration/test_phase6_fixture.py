"""Phase 6 end-to-end on the synthetic fixture: A/B/C configurations, row identity, firewall and the test lock."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import numpy as np
import polars as pl
import pytest

ROOT = Path(__file__).resolve().parents[2]
pytest.importorskip("lightgbm")
sys.path.insert(0, str(ROOT / "src"))

from marketpulse.ml import design as D  # noqa: E402
from marketpulse.ml import phase5 as P5  # noqa: E402
from marketpulse.ml import phase6 as P6  # noqa: E402
from marketpulse.ml.tasks import LABEL_COLUMNS, TASKS  # noqa: E402

CONFIGS = {"A_market", "B_news_calendar", "C_market_news"}


def mp6() -> ModuleType:
    spec = importlib.util.spec_from_file_location("mp6_cli", ROOT / "scripts" / "phase6" / "mp6.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mp6_cli"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def run(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict, Path, ModuleType]:
    cli = mp6()
    out = tmp_path_factory.mktemp("p6")
    return cli.run_fixture(out), out, cli


def test_fixture_outputs_stamp_and_verdicts(run: tuple[dict, Path, ModuleType]) -> None:
    res, out, _ = run
    assert res["evidence_status"].startswith("SYNTHETIC")
    assert set(res["fit"]["A_refit_identical"]) == set(TASKS)
    assert all(res["fit"]["A_refit_identical"].values()), "A refit must reproduce the frozen Phase 5 predictions"
    for t, r in res["evaluate"].items():
        if t == "H3":
            assert r is not None and {"difference", "boot_ci95_lo", "boot_ci95_hi"} <= set(r)
            continue
        assert r["p_id"] == P6.P_IDS[t]
        assert r["verdict"] in {"improvement", "worse", "equivalent_within_delta", "inconclusive"}
    freeze = json.loads((out / "reports" / "freeze.json").read_text(encoding="utf-8"))
    for t in TASKS:
        assert {"C_market_news", "B_news_calendar", "precision_rule"} <= set(freeze["tasks"][t])
    assert freeze["phase5_freeze_sha256"] and freeze["prediction_hashes"]


def test_configurations_share_one_row_index(run: tuple[dict, Path, ModuleType]) -> None:
    _, out, _ = run
    for t in TASKS:
        p = pl.read_parquet(out / "data" / "predictions" / f"{t}.parquet")
        assert set(p["model"].unique().to_list()) == CONFIGS
        ids = {m: g.sort("sample_id")["sample_id"].to_list() for (m,), g in p.group_by(["model"])}
        assert ids["A_market"] == ids["B_news_calendar"] == ids["C_market_news"]
        assert set(p["evidence_status"].unique().to_list()) == {P5.EVIDENCE_SYNTHETIC}
        v = p.drop_nulls("value")["value"]
        if TASKS[t].kind == "event":
            assert ((v > 0) & (v < 1)).all()
        else:
            assert (v >= 0).all()


def test_feature_sets_c_extends_a_and_b_has_no_price_history(run: tuple[dict, Path, ModuleType]) -> None:
    _, out, _ = run
    fit = json.loads((out / "reports" / "fit.json").read_text(encoding="utf-8"))
    n1 = set(P6.n1_names())
    assert len(n1) == 13
    for t, info in fit.items():
        fs = info["feature_set_A"]
        names = info["features"]
        assert set(names[f"{fs}+N"]) == set(names[fs]) | n1
        b = set(names["NEWS_ONLY"])
        assert n1 <= b and b - n1 <= set(D.CALENDAR), f"{t}: B may only add calendar features to N1"
        for cols in names.values():
            assert "security_id" not in cols
            assert not set(cols) & set(LABEL_COLUMNS)


def test_primary_loss_is_pinball_half_mae_for_continuous(run: tuple[dict, Path, ModuleType]) -> None:
    _, out, _ = run
    prim = pl.read_csv(out / "reports" / "test" / "primary_P1_P4.csv")
    met = pl.read_csv(out / "reports" / "test" / "test_metrics.csv")
    for t in ("RANGE_CONT", "GAP_CONT"):
        row = prim.filter(pl.col("task") == t).row(0, named=True)
        a = met.filter((pl.col("task") == t) & (pl.col("model") == "A_market")).row(0, named=True)
        if row["rows"] == a["rows"]:
            assert np.isclose(row["loss_reference"], a["mae"] / 2)
    ev = met.filter(pl.col("task") == "GAP_EVENT")
    assert "op_f1" in ev.columns


def test_fit_stage_sees_no_test_labels(run: tuple[dict, Path, ModuleType]) -> None:
    _, out, cli = run
    ctx = cli.fixture_ctx(out)
    feats = P5.market_feature_table(ctx.spec5)
    news = P6.news_frame(ctx.news_path)
    td = cli._load(ctx, "RANGE_EVENT", feats, news, False)
    test = td.partition == "test"
    assert test.any()
    assert np.isnan(td.y[test]).all()


def _dummy_ctx() -> SimpleNamespace:
    return SimpleNamespace(prereg="experiments/preregistrations/phase6_v1.md")


def test_real_evaluate_refuses_without_logged_unlock(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    cli = mp6()
    ready = [{"id": "P6-G1", "requirement": "x", "status": "PASS", "evidence": "", "critical": True}]
    monkeypatch.setattr(cli, "real_ctx", _dummy_ctx)
    monkeypatch.setattr(cli, "check_all", lambda ctx: ready)

    def boom(*_a: object, **_k: object) -> None:
        raise cli.TestLockError("no logged test unlock")
    monkeypatch.setattr(cli, "require_logged_unlock", boom)
    assert cli.main(["evaluate"]) == 3
    assert "no logged test unlock" in capsys.readouterr().err


def test_real_stages_refuse_when_a_gate_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    cli = mp6()
    blocked = [{"id": "P6-G1", "requirement": "x", "status": "FAIL", "evidence": "forced", "critical": True}]
    monkeypatch.setattr(cli, "real_ctx", _dummy_ctx)
    monkeypatch.setattr(cli, "check_all", lambda ctx: blocked)
    for stage in ("fit", "freeze", "evaluate"):
        assert cli.main([stage]) == 3


def test_fixture_refuses_reports_dir() -> None:
    assert mp6().main(["fixture", "--out", str(ROOT / "reports" / "x")]) == 2
