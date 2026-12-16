"""Trailing per-security event thresholds and event labels.

For origin t: window = the `lookback` most recent VALID observations of the series with
session <= t (inclusive of t when valid). Primary method: order statistic k (1-based k-th
smallest). Fewer than `lookback` valid observations -> null threshold (never a shorter window).
The target session (t+1) can never enter: only sessions <= t are searched.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import polars as pl
from numpy.lib.stride_tricks import sliding_window_view


@dataclass(frozen=True)
class ThresholdPolicy:
    name: str
    method: str          # order_statistic | linear
    lookback: int = 252
    k: int | None = None
    q: float | None = None
    version: str = "mp-target-contract-v1"

    def window_stat(self, windows: np.ndarray) -> np.ndarray:
        if self.method == "order_statistic":
            assert self.k is not None and 1 <= self.k <= self.lookback
            return np.partition(windows, self.k - 1, axis=1)[:, self.k - 1]
        if self.method == "linear":
            assert self.q is not None
            return np.quantile(windows, self.q, axis=1, method="linear")
        raise ValueError(f"unknown method {self.method}")


def policies_from_config(cfg: dict) -> list[ThresholdPolicy]:  # type: ignore[type-arg]
    ev = cfg["events"]
    lb = int(ev["lookback_valid_observations"])
    ver = f"{cfg['id']}-v{cfg['version']}"
    out = [ThresholdPolicy(ev["primary"]["name"], ev["primary"]["method"], lb, ev["primary"].get("k"),
                           ev["primary"].get("q"), ver)]
    out += [ThresholdPolicy(s["name"], s["method"], lb, s.get("k"), s.get("q"), ver) for s in ev.get("sensitivity", [])]
    return out


def trailing_thresholds(bars_prepared: pl.DataFrame, series: str, policy: ThresholdPolicy) -> pl.DataFrame:
    """Per (security_id, session_date) of every bar row: threshold over valid obs ending at that session."""
    out = []
    for (sec,), g in bars_prepared.sort("session_date").group_by(["security_id"], maintain_order=True):
        sessions = g["session_date"].to_numpy()
        valid = g.filter(pl.col(series).is_not_null())
        v_sessions = valid["session_date"].to_numpy()
        v_vals = valid[series].to_numpy().astype(float)
        n_valid_le = np.searchsorted(v_sessions, sessions, side="right")  # valid obs with session <= t
        thr = np.full(len(sessions), np.nan)
        w_start: list[object] = [None] * len(sessions)
        w_end: list[object] = [None] * len(sessions)
        if len(v_vals) >= policy.lookback:
            stats = policy.window_stat(sliding_window_view(v_vals, policy.lookback))  # row r = obs r..r+lookback-1
            ok = np.flatnonzero(n_valid_le >= policy.lookback)
            end_idx = n_valid_le[ok] - 1
            thr[ok] = stats[end_idx - (policy.lookback - 1)]
            v_dates = valid["session_date"].to_list()
            for i, e in zip(ok.tolist(), end_idx.tolist()):
                w_end[i] = v_dates[e]
                w_start[i] = v_dates[e - (policy.lookback - 1)]
        out.append(pl.DataFrame({
            "security_id": [sec] * len(sessions), "session_date": sessions,
            f"{series}_thr": thr, f"{series}_thr_n_obs": np.minimum(n_valid_le, policy.lookback),
            f"{series}_thr_window_start": w_start, f"{series}_thr_window_end": w_end,
        }, schema_overrides={f"{series}_thr_window_start": pl.Date, f"{series}_thr_window_end": pl.Date})
            .with_columns(pl.col(f"{series}_thr").fill_nan(None)))
    return pl.concat(out) if out else pl.DataFrame()


def attach_events(samples_with_labels: pl.DataFrame, bars_prepared: pl.DataFrame,
                  policy: ThresholdPolicy) -> pl.DataFrame:
    """Add y_range_event / y_gap_event (+ threshold metadata) for one policy, keyed at the ORIGIN."""
    df = samples_with_labels
    for series, label, y in (("range_log", "y_range_event", "y_range_log"), ("gap_abs_log", "y_gap_event", "y_gap_abs_log")):
        th = trailing_thresholds(bars_prepared, series, policy).rename(
            {"session_date": "forecast_origin_session"})
        prefix = label.removeprefix("y_").removesuffix("_event")
        th = th.rename({c: c.replace(series, prefix) for c in th.columns if c.startswith(series)})
        df = df.join(th, on=["security_id", "forecast_origin_session"], how="left")
        thr = pl.col(f"{prefix}_thr")
        df = df.with_columns(
            pl.when(thr.is_not_null() & pl.col(y).is_not_null()).then(pl.col(y) > thr).alias(label),
            pl.when(thr.is_null()).then(pl.lit("insufficient_history"))
            .when(pl.col(y).is_null()).then(pl.lit("target_null")).otherwise(None).alias(f"{label}_reason"),
        )
    return df.with_columns(threshold_policy=pl.lit(policy.name), threshold_method=pl.lit(policy.method),
                           threshold_k=pl.lit(policy.k), threshold_q=pl.lit(policy.q),
                           threshold_lookback=pl.lit(policy.lookback), threshold_policy_version=pl.lit(policy.version))
