"""Chronological partition assignment by target_session from an approved split config.

Only boundaries with status ACCEPTED are applied; every other session is 'unassigned_unfrozen'.
A manifest with any UNFROZEN boundary can never be reported as final.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import polars as pl


class SplitNotFinal(RuntimeError):
    pass


def accepted_boundaries(cfg: dict[str, Any]) -> dict[str, tuple[date, date]]:
    out = {}
    for name, b in cfg["boundaries"].items():
        if b.get("status") == "ACCEPTED":
            out[name] = (date.fromisoformat(str(b["start"])), date.fromisoformat(str(b["end"])))
    names = sorted(out, key=lambda n: out[n][0])
    for a, b in zip(names, names[1:]):
        if out[a][1] >= out[b][0]:
            raise ValueError(f"overlapping partitions {a} and {b}")
    return out


def assign_partition(df: pl.DataFrame, cfg: dict[str, Any]) -> pl.DataFrame:
    expr: pl.Expr = pl.lit(cfg.get("unassigned_label", "unassigned_unfrozen"))
    for name, (lo, hi) in accepted_boundaries(cfg).items():
        expr = pl.when(pl.col("target_session").is_between(lo, hi)).then(pl.lit(name)).otherwise(expr)
    return df.with_columns(partition=expr)


def split_manifest(df: pl.DataFrame, cfg: dict[str, Any], cfg_sha256: str) -> dict[str, Any]:
    per = df.group_by("target_session").agg(pl.col("partition").n_unique().alias("n"))
    if per.filter(pl.col("n") > 1).height:
        raise AssertionError("a target session spans multiple partitions")
    statuses = {k: v.get("status") for k, v in cfg["boundaries"].items()}
    counts = df.group_by("partition").agg(samples=pl.len(), sessions=pl.col("target_session").n_unique(),
                                          first=pl.col("target_session").min(), last=pl.col("target_session").max())
    return {"split_id": f"{cfg['id']}-v{cfg['version']}", "config_sha256": cfg_sha256,
            "status": "FINAL" if all(s == "ACCEPTED" for s in statuses.values()) else "PARTIALLY_FROZEN",
            "boundary_status": statuses, "partition_key": "target_session",
            "partitions": [{k: str(v) for k, v in r.items()} for r in counts.sort("partition").to_dicts()]}


def require_final(manifest: dict[str, Any]) -> None:
    if manifest["status"] != "FINAL":
        raise SplitNotFinal(f"split {manifest['split_id']} is {manifest['status']}: {manifest['boundary_status']}")
