"""Historical replay: what was knowable at cutoff(T), and — separately — what happened afterwards.

The inputs bundle contains only bars with session ≤ T and news eligible at an origin ≤ T (lag rule, D-039).
The outcome is returned in its own structure, and only when its target session is within visible_until.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import polars as pl

from marketpulse.serving import queries as q
from marketpulse.serving.store import ServingStore


def inputs_at(store: ServingStore, security_id: str, origin: date, bar_sessions: int, news_window: int) -> dict[str, Any]:
    store.check_date(origin)
    fc = q.forecast_cards(store, security_id, origin)  # raises NotFound for a non-sample origin
    b = (store.scan("bars").filter((pl.col("security_id") == security_id) & (pl.col("session_date") <= origin))
         .sort("session_date").tail(bar_sessions).collect())
    return {"security_id": security_id, "origin": origin.isoformat(), "cutoff_utc": fc["forecast_cutoff_utc"],
            "target_session": fc["target_session"], "bars": q._rows(b),
            "news": q.news_at(store, security_id, origin, news_window), "forecast": fc}


def outcome_after(store: ServingStore, security_id: str, origin: date) -> dict[str, Any]:
    return q.outcome(store, security_id, origin)
