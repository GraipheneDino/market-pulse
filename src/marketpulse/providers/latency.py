"""First-observed news capture and latency analysis (provider-agnostic).

Each poll yields articles; the store records the FIRST time MarketPulse saw each article id.
Records are append-only JSON lines. Analysis computes, per origin session, the share of
articles with ``provider_published_at <= cutoff`` that had been observed by the cutoff.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class ObservedArticle:
    provider_id: str
    article_id: str
    provider_published_at: str   # as reported by provider (UTC ISO 8601)
    first_observed_at: str       # when our poller first received it (UTC)
    ingested_at: str             # when durably written (UTC)
    forecast_cutoff_at: str      # cutoff of the origin session being monitored (UTC)
    poll_request_id: str | None
    tickers: tuple[str, ...]


class FirstSeenStore:
    """Append-only JSONL store keyed by (provider_id, article_id); first observation wins."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._seen: set[tuple[str, str]] = set()
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                self._seen.add((r["provider_id"], r["article_id"]))

    def add(self, art: ObservedArticle) -> bool:
        key = (art.provider_id, art.article_id)
        if key in self._seen:
            return False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(art), sort_keys=True) + "\n")
        self._seen.add(key)
        return True


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


@dataclass(frozen=True)
class CutoffCompleteness:
    forecast_cutoff_at: str
    n_published_by_cutoff: int          # among articles eventually observed
    n_observed_by_cutoff: int
    completeness: float | None          # observed_by_cutoff / published_by_cutoff
    latency_seconds_p50: float | None   # first_observed - published, all articles
    latency_seconds_p95: float | None
    n_negative_latency: int             # published after first seen (timestamp anomaly)


def _quantile(xs: list[float], q: float) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    k = max(0, min(len(s) - 1, int(-(-q * len(s) // 1)) - 1))  # ceil(q*n)-th order statistic
    return s[k]


def cutoff_completeness(records: Iterable[ObservedArticle], cutoff_at: str) -> CutoffCompleteness:
    cut = _dt(cutoff_at)
    rs = [r for r in records if r.forecast_cutoff_at == cutoff_at]
    pub_by_cut = [r for r in rs if _dt(r.provider_published_at) <= cut]
    obs_by_cut = [r for r in pub_by_cut if _dt(r.first_observed_at) <= cut]
    lat = [(_dt(r.first_observed_at) - _dt(r.provider_published_at)).total_seconds() for r in rs]
    return CutoffCompleteness(
        forecast_cutoff_at=cutoff_at,
        n_published_by_cutoff=len(pub_by_cut),
        n_observed_by_cutoff=len(obs_by_cut),
        completeness=(len(obs_by_cut) / len(pub_by_cut)) if pub_by_cut else None,
        latency_seconds_p50=_quantile(lat, 0.5),
        latency_seconds_p95=_quantile(lat, 0.95),
        n_negative_latency=sum(1 for x in lat if x < 0),
    )
