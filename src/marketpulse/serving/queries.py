"""Typed read-only queries over a ServingStore. Every function enforces the visibility boundary.

Returned structures are plain dicts/lists (JSON-ready). Dates are ISO strings.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import polars as pl

from marketpulse.core.calendar import session_dates
from marketpulse.serving.status import UNAVAILABLE, card_status, log_to_pct, prob_to_pct
from marketpulse.serving.store import BeyondVisible, NotFound, ServingStore

TASK_LABEL = {"RANGE_CONT": "Intraday range", "GAP_CONT": "Overnight gap", "RANGE_EVENT": "Unusual range event",
              "GAP_EVENT": "Unusual gap event"}
CONTINUOUS = ("RANGE_CONT", "GAP_CONT")


def _iso(d: Any) -> Any:
    return d.isoformat() if hasattr(d, "isoformat") else d


def _rows(df: pl.DataFrame) -> list[dict[str, Any]]:
    return [{k: _iso(v) for k, v in r.items()} for r in df.to_dicts()]


def _display(task: str, v: float | None) -> float | None:
    return log_to_pct(v) if task in CONTINUOUS else prob_to_pct(v)


def model_version(store: ServingStore, model: str) -> str:
    i = store.manifest["inputs"]
    return f"{model}@cfg:{(i.get('baseline_config_sha256') or '')[:8]}/run:{i['phase4_run_sha256'][:8]}"


def health(store: ServingStore) -> dict[str, Any]:
    m = store.manifest
    return {"store_id": m["store_id"], "mode": m["mode"], "visible_until": m["visible_until"],
            "universe_version": m["universe_version"], "evidence_status": m["evidence_status"], "inputs": m["inputs"],
            "models": m["models"], "caveats": m["caveats"], "built_utc": m["built_utc"],
            "tables": {k: v.get("rows") for k, v in m["tables"].items() if "rows" in v}}


def list_securities(store: ServingStore, as_of: date) -> list[dict[str, Any]]:
    store.check_date(as_of)
    df = (store.scan("securities").filter((pl.col("start_date") <= as_of) & (pl.col("end_date") >= as_of))
          .select("security_id", "ticker", "rank", "year", "start_date",
                  pl.min_horizontal("end_date", pl.lit(store.visible_until)).alias("end_date"))
          .sort("rank").collect())
    return _rows(df)


def _meta(store: ServingStore, security_id: str, origin: date) -> dict[str, Any]:
    m = store.scan("samples_meta").filter((pl.col("security_id") == security_id)
                                          & (pl.col("forecast_origin_session") == origin)).collect()
    if m.height == 0:
        raise NotFound(f"no forecast sample for {security_id} at origin {origin} (not a member session or not a trading day)")
    return m.to_dicts()[0]


def forecast_cards(store: ServingStore, security_id: str, origin: date) -> dict[str, Any]:
    store.check_date(origin)
    meta = _meta(store, security_id, origin)
    fc = store.scan("forecasts").filter((pl.col("security_id") == security_id) & (pl.col("origin") == origin)).collect()
    by = {(r["task"], r["model"]): r for r in fc.to_dicts()}
    cards = []
    for task, spec in store.manifest["models"].items():
        prim = by.get((task, spec["primary"]), {})
        value = prim.get("value")
        status, reasons = card_status(value, prim.get("reason"), meta)
        thr = meta.get("range_thr") if task == "RANGE_EVENT" else meta.get("gap_thr") if task == "GAP_EVENT" else None
        cards.append({
            "task": task, "label": TASK_LABEL[task], "unit": "%" if task in CONTINUOUS else "probability %",
            "model": spec["primary"], "model_version": model_version(store, spec["primary"]),
            "value_raw": value, "value_display": None if status == UNAVAILABLE else _display(task, value),
            "status": status, "reasons": reasons,
            "event_threshold_pct": log_to_pct(thr) if thr is not None else None,
            "context": [{"model": cm, "value_display": _display(task, by.get((task, cm), {}).get("value")),
                         "reason": by.get((task, cm), {}).get("reason")} for cm in spec.get("context", [])],
        })
    return {"security_id": security_id, "ticker": meta.get("ticker"), "origin": origin.isoformat(),
            "forecast_cutoff_utc": _iso(meta.get("forecast_cutoff_at")), "target_session": _iso(meta.get("target_session")),
            "origin_bar_availability": meta.get("origin_bar_availability"),
            "threshold_policy": meta.get("threshold_policy"), "cards": cards}


def risk(store: ServingStore, security_id: str, origin: date) -> dict[str, Any]:
    f = forecast_cards(store, security_id, origin)
    meta = _meta(store, security_id, origin)
    f["cards"] = [c for c in f["cards"] if c["task"].endswith("EVENT")]
    f["thresholds"] = {k: _iso(meta.get(k)) for k in ("range_thr", "gap_thr", "range_thr_window_start", "range_thr_window_end",
                                                      "gap_thr_window_start", "gap_thr_window_end", "threshold_method",
                                                      "threshold_k", "threshold_lookback")}
    return f


def history(store: ServingStore, security_id: str, start: date, end: date, max_sessions: int) -> dict[str, Any]:
    end = store.clamp(end)
    if start > end:
        raise BeyondVisible(f"start {start} is after the visible end {end}")
    prim = {t: s["primary"] for t, s in store.manifest["models"].items()}
    fc = store.scan("forecasts").filter((pl.col("security_id") == security_id) & pl.col("origin").is_between(start, end)).collect()
    if fc.height == 0:
        raise NotFound(f"no forecasts for {security_id} between {start} and {end}")
    fc = fc.join(pl.DataFrame({"task": list(prim), "model": list(prim.values())}), on=["task", "model"], how="semi")
    wide = fc.pivot(on="task", index=["sample_id", "origin", "target"], values="value").sort("origin").tail(max_sessions)
    oc = store.scan("outcomes").filter((pl.col("security_id") == security_id)
                                       & (pl.col("target_session") <= store.visible_until)).collect()
    wide = wide.join(oc.select("sample_id", "y_range_log", "y_gap_abs_log", "y_range_event", "y_gap_event"), on="sample_id",
                     how="left")
    wide = wide.with_columns(pl.when(pl.col("target") > store.visible_until).then(None).otherwise(pl.col(c)).alias(c)
                             for c in ("y_range_log", "y_gap_abs_log", "y_range_event", "y_gap_event"))
    pts = []
    for r in wide.to_dicts():
        pts.append({"origin": _iso(r["origin"]), "target": _iso(r["target"]),
                    "range_forecast_pct": log_to_pct(r.get("RANGE_CONT")), "range_realised_pct": log_to_pct(r.get("y_range_log")),
                    "gap_forecast_pct": log_to_pct(r.get("GAP_CONT")), "gap_realised_pct": log_to_pct(r.get("y_gap_abs_log")),
                    "range_event_p_pct": prob_to_pct(r.get("RANGE_EVENT")), "range_event_realised": r.get("y_range_event"),
                    "gap_event_p_pct": prob_to_pct(r.get("GAP_EVENT")), "gap_event_realised": r.get("y_gap_event")})
    return {"security_id": security_id, "start": start.isoformat(), "end": end.isoformat(), "models": prim, "points": pts}


def market(store: ServingStore, security_id: str, start: date, end: date) -> dict[str, Any]:
    end = store.clamp(end)
    b = (store.scan("bars").filter((pl.col("security_id") == security_id) & pl.col("session_date").is_between(start, end))
         .sort("session_date").collect())
    if b.height == 0:
        raise NotFound(f"no bars for {security_id} between {start} and {end}")
    return {"security_id": security_id, "end": end.isoformat(), "bars": _rows(b)}


def outcome(store: ServingStore, security_id: str, origin: date) -> dict[str, Any]:
    store.check_date(origin)
    meta = _meta(store, security_id, origin)
    target = meta["target_session"]
    store.check_date(target)
    o = store.scan("outcomes").filter(pl.col("sample_id") == meta["sample_id"]).collect()
    r = o.to_dicts()[0] if o.height else {}
    return {"security_id": security_id, "origin": origin.isoformat(), "target_session": _iso(target),
            "range_realised_pct": log_to_pct(r.get("y_range_log")), "gap_realised_pct": log_to_pct(r.get("y_gap_abs_log")),
            "gap_signed_pct": log_to_pct(r.get("y_gap_signed_log")),
            "range_event": r.get("y_range_event"), "gap_event": r.get("y_gap_event"),
            "available": bool(r), "reason": None if r else meta.get("range_label_reason") or "outcome_not_available"}


def _window_start(origin: date, window: int) -> date:
    s = [d for d in session_dates() if d <= origin]
    return s[-window] if len(s) >= window else s[0]


def news_at(store: ServingStore, security_id: str, origin: date, window: int) -> dict[str, Any]:
    """Articles ELIGIBLE at this origin under the lag rule (eligible_origin_session in the last `window` sessions).
    Articles merely dated on or before the origin but not yet eligible are NOT shown (replay must not leak)."""
    store.check_date(origin)
    w0 = _window_start(origin, window)
    n = (store.scan("news").filter((pl.col("security_id") == security_id)
                                   & (pl.col("eligibility_status") == "eligible")
                                   & pl.col("eligible_origin_session").is_between(w0, origin))
         .sort("eligible_origin_session", "source_date", "article_id", descending=[True, True, False]).collect())
    items = _rows(n.select("article_id", "title", "publisher", "url", "source_date", "timestamp_class", "effective_class",
                           "eligible_origin_session", "dup_group_id"))
    for it in items:
        it["used_in_forecast"] = False
        it["role"] = "context only: eligible under the date-only lag rule (D-039); no Phase 4 model uses news"
    return {"security_id": security_id, "origin": origin.isoformat(), "window_sessions": window,
            "window_start": w0.isoformat(), "articles": len(items),
            "distinct_events": n["dup_group_id"].n_unique() if n.height else 0, "items": items}


def reliability(store: ServingStore, security_id: str | None, as_of: date | None, window: int) -> dict[str, Any]:
    if security_id is None:
        out = {}
        for name in ("baseline_metrics_continuous.csv", "baseline_metrics_events.csv",
                     "baseline_head_to_head_continuous.csv", "baseline_head_to_head_events.csv",
                     "coverage_and_exclusions.csv", "reliability_tables.csv"):
            try:
                out[name.removesuffix(".csv")] = _rows(store.metrics(name))
            except NotFound:
                out[name.removesuffix(".csv")] = []
        return {"scope": "aggregate (Phase 4 published metrics)", "tables": out}
    as_of = store.clamp(as_of or store.visible_until)
    fc = store.scan("forecasts").filter((pl.col("security_id") == security_id) & (pl.col("target") <= as_of)).collect()
    oc = store.scan("outcomes").filter((pl.col("security_id") == security_id) & (pl.col("target_session") <= as_of)).collect()
    if fc.height == 0:
        raise NotFound(f"no forecasts for {security_id} up to {as_of}")
    j = fc.join(oc.select("sample_id", "y_range_log", "y_gap_abs_log", "y_range_event", "y_gap_event"), on="sample_id")
    ycol = {"RANGE_CONT": "y_range_log", "GAP_CONT": "y_gap_abs_log", "RANGE_EVENT": "y_range_event", "GAP_EVENT": "y_gap_event"}
    res = []
    for task, spec in store.manifest["models"].items():
        last = (j.filter((pl.col("task") == task) & pl.col("value").is_not_null() & pl.col(ycol[task]).is_not_null())
                .select("target").unique().sort("target").tail(window))
        sub = j.filter((pl.col("task") == task) & pl.col("target").is_in(last["target"].implode()))
        loss = ((pl.col("value") - pl.col(ycol[task])).abs() if task in CONTINUOUS
                else (pl.col("value") - pl.col(ycol[task])) ** 2)
        per = sub.with_columns(loss=loss).group_by("model").agg(loss=pl.col("loss").mean(), n=pl.len()).sort("model")
        res.append({"task": task, "metric": "MAE (log units)" if task in CONTINUOUS else "Brier", "targets": last.height,
                    "as_of": as_of.isoformat(), "models": _rows(per), "primary": spec["primary"]})
    return {"scope": f"{security_id}: last {window} target sessions up to {as_of} (descriptive)", "tasks": res}
