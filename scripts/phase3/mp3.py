"""MarketPulse Phase 3 CLI.

Exit codes: 0 ok · 2 contract/config error · 3 BLOCKED (prerequisites missing) · 4 check failed.
Real datasets require Phase 2 canonical inputs; until they exist every real build exits 3.
`--fixture` runs on the deterministic SYNTHETIC fixture universe (test evidence only).

  inspect-sources                      list Phase 1/2 prerequisites and their presence
  build [--fixture] [--out DIR]        full deterministic build (labels, features, views, reports)
  build-labels | build-market-features | build-news-features | build-views
                                       aliases of `build` (the stages are coupled by sample ids);
                                       they print the requested stage's outputs
  split-manifest --build DIR           print the split manifest of a build
  quality-check --build DIR            verify build invariants
  leakage-test                         run the Phase 3 unit + leakage test suites
  rebuild --manifest DIR/lineage.json  rebuild from the recorded input/config and compare hashes
All commands accept --dry-run.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import polars as pl  # noqa: E402

from marketpulse.core.config import ConfigError, load_config  # noqa: E402
from marketpulse.datasets.contracts import ContractError, Phase3Inputs  # noqa: E402

EXIT_OK, EXIT_CONTRACT, EXIT_BLOCKED, EXIT_CHECK = 0, 2, 3, 4
STAGE_PREFIX = {"build-labels": "labels/", "build-market-features": "features/market",
                "build-news-features": "features/news_", "build-views": "datasets/", "build": ""}


def prerequisites() -> dict[str, object]:
    cfg = load_config("configs/dataset_build/v1.yaml").data
    items = {"phase1_gate": cfg["phase1_inputs"]["gate_decision"], **{f"phase2_{k}": v for k, v in cfg["phase2_inputs"].items()}}
    status = {k: (ROOT / v).exists() for k, v in items.items()}
    blocked = [k for k, ok in status.items() if not ok]
    return {"items": items, "present": status, "blocked_by": blocked, "status": "BLOCKED" if blocked else "READY"}


def load_inputs(fixture: bool) -> Phase3Inputs | None:
    if fixture:
        from marketpulse.datasets import fixtures as fx
        return Phase3Inputs.checked(fx.bars(), fx.security_master(), fx.news(), fx.coverage())
    pre = prerequisites()
    if pre["status"] != "READY":
        return None
    p = pre["items"]
    return Phase3Inputs.checked(pl.read_parquet(ROOT / str(p["phase2_canonical_bars"])),  # type: ignore[index]
                                pl.read_parquet(ROOT / str(p["phase2_security_master"])),  # type: ignore[index]
                                pl.read_parquet(ROOT / str(p["phase2_canonical_news"])),  # type: ignore[index]
                                pl.read_parquet(ROOT / str(p["phase2_news_coverage"])))  # type: ignore[index]


def cmd_build(a: argparse.Namespace) -> int:
    from marketpulse.datasets.pipeline import build_all
    out = Path(a.out or (ROOT / "data" / "processed" / ("fixture_build" if a.fixture else "phase3")))
    if a.dry_run:
        print(json.dumps({"would_build": "fixture" if a.fixture else "phase2_inputs", "out": str(out),
                          "prerequisites": prerequisites()}, indent=1))
        return EXIT_OK
    inputs = load_inputs(a.fixture)
    if inputs is None:
        print(json.dumps({"status": "BLOCKED", **prerequisites()}, indent=1))
        return EXIT_BLOCKED
    res = build_all(inputs, out, a.dataset_version, "fixture" if a.fixture else "phase2")
    pre = STAGE_PREFIX[a.command]
    c = res.manifest["content"]
    print(json.dumps({"status": "BUILT", "input": c["input"], "out": str(out), "content_sha256": res.manifest["content_sha256"],
                      "outputs": {k: v for k, v in c["output_logical_hashes"].items() if k.startswith(pre)},
                      "row_counts": c["row_counts"] if a.command in ("build", "build-views") else None}, indent=1))
    return EXIT_OK


def cmd_split(a: argparse.Namespace) -> int:
    p = Path(a.build) / "reports" / "split_manifest.json"
    if not p.exists():
        print(f"no split manifest at {p}", file=sys.stderr)
        return EXIT_CONTRACT
    print(p.read_text(encoding="utf-8"))
    return EXIT_OK


def cmd_quality(a: argparse.Namespace) -> int:
    b = Path(a.build)
    lin = json.loads((b / "lineage.json").read_text(encoding="utf-8"))["content"]
    s = pl.read_parquet(b / "labels" / "samples_labels.parquet")
    ex = pl.read_csv(b / "reports" / "exclusions.csv")
    checks = {
        "sample_ids_unique": s["sample_id"].n_unique() == s.height,
        "target_after_origin": bool((s["target_session"] > s["forecast_origin_session"]).all()),
        "one_partition_per_target_session":
            s.group_by("target_session").agg(pl.col("partition").n_unique())["partition"].max() == 1,
        "exclusions_account_for_all_samples": all(
            ex.filter((pl.col("family") == f) & (pl.col("view") == "market_only"))["len"].sum() == s.height
            for f in ("range_continuous", "gap_continuous", "range_event", "gap_event")),
        "split_not_reported_final": lin["split"]["status"] != "FINAL"
        or all(v == "ACCEPTED" for v in lin["split"]["boundary_status"].values()),
    }
    print(json.dumps(checks, indent=1))
    return EXIT_OK if all(checks.values()) else EXIT_CHECK


def cmd_leakage(a: argparse.Namespace) -> int:
    args = [sys.executable, "-m", "pytest", "tests/leakage", "tests/unit/test_phase3_labels.py",
            "tests/unit/test_phase3_market_features.py", "tests/unit/test_phase3_news.py", "-q"]
    if a.dry_run:
        print(" ".join(args))
        return EXIT_OK
    return EXIT_OK if subprocess.run(args, cwd=ROOT).returncode == 0 else EXIT_CHECK


def cmd_rebuild(a: argparse.Namespace) -> int:
    from marketpulse.datasets.pipeline import build_all
    man = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    c = man["content"]
    if c["input"] != "fixture":
        inputs = load_inputs(False)
        if inputs is None:
            print(json.dumps({"status": "BLOCKED", **prerequisites()}, indent=1))
            return EXIT_BLOCKED
    else:
        inputs = load_inputs(True)
    if a.dry_run:
        print(json.dumps({"would_rebuild": c["input"], "expected_content_sha256": man["content_sha256"]}))
        return EXIT_OK
    with tempfile.TemporaryDirectory() as tmp:
        res = build_all(inputs, Path(tmp), c["dataset_version"], c["input"])  # type: ignore[arg-type]
    same = res.manifest["content_sha256"] == man["content_sha256"]
    diff = sorted(k for k, v in c["output_logical_hashes"].items() if res.manifest["content"]["output_logical_hashes"].get(k) != v)
    print(json.dumps({"identical": same, "expected": man["content_sha256"], "actual": res.manifest["content_sha256"],
                      "differing_outputs": diff}, indent=1))
    return EXIT_OK if same else EXIT_CHECK


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mp3", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    sp = sub.add_parser("inspect-sources")
    sp.add_argument("--dry-run", action="store_true")
    for name in STAGE_PREFIX:
        b = sub.add_parser(name)
        b.add_argument("--fixture", action="store_true")
        b.add_argument("--out")
        b.add_argument("--dataset-version", default="mp-dataset-v1")
        b.add_argument("--dry-run", action="store_true")
    for name in ("split-manifest", "quality-check"):
        q = sub.add_parser(name)
        q.add_argument("--build", required=True)
        q.add_argument("--dry-run", action="store_true")
    lk = sub.add_parser("leakage-test")
    lk.add_argument("--dry-run", action="store_true")
    rb = sub.add_parser("rebuild")
    rb.add_argument("--manifest", required=True)
    rb.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.command == "inspect-sources":
            pre = prerequisites()
            print(json.dumps(pre, indent=1))
            return EXIT_BLOCKED if pre["status"] == "BLOCKED" else EXIT_OK
        if a.command in STAGE_PREFIX:
            return cmd_build(a)
        if a.command == "split-manifest":
            return cmd_split(a)
        if a.command == "quality-check":
            return cmd_quality(a)
        if a.command == "leakage-test":
            return cmd_leakage(a)
        return cmd_rebuild(a)
    except (ContractError, ConfigError) as exc:
        print(json.dumps({"status": "CONTRACT_ERROR", "error": str(exc)}), file=sys.stderr)
        return EXIT_CONTRACT


if __name__ == "__main__":
    sys.exit(main())
