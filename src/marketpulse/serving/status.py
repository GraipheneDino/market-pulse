"""Per-card forecast status (architecture §3.3) and display units.

Unavailable: no forecast value (reason code shown, no number).
Degraded:    a forecast exists but a row-specific warning applies (early-close target, ticker mapping).
Valid:       otherwise.
Global caveats (unverified bar finalisation, survivorship, assumed news coverage) are shown as a banner,
not as a per-row downgrade, because they apply to every row equally.
Target-session attributes that are only known from target-day data (e.g. inferred dividend ex-date)
are never used here: that would be look-ahead.
"""

from __future__ import annotations

import math
from typing import Any

VALID, DEGRADED, UNAVAILABLE = "Valid", "Degraded", "Unavailable"


def card_status(value: float | None, reason: str | None, meta: dict[str, Any]) -> tuple[str, list[str]]:
    if value is None or (isinstance(value, float) and not math.isfinite(value)):
        return UNAVAILABLE, [reason or "no_forecast"]
    warnings = []
    if meta.get("target_is_early_close"):
        warnings.append("target_session_early_close")
    if meta.get("ticker_mapping_status") not in (None, "effective_dated"):
        warnings.append(f"ticker_mapping:{meta.get('ticker_mapping_status')}")
    return (DEGRADED, warnings) if warnings else (VALID, [])


def log_to_pct(y: float | None) -> float | None:
    """100·(exp(y) − 1): a log range/gap as a percentage."""
    return None if y is None or not math.isfinite(y) else 100.0 * (math.exp(y) - 1.0)


def prob_to_pct(p: float | None) -> float | None:
    return None if p is None or not math.isfinite(p) else 100.0 * p
