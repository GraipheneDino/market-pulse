"""Minimal Massive (formerly Polygon.io) REST client for Phase 1 smoke tests.

- The key is read only from the ``MARKETPULSE_MASSIVE_API_KEY`` environment variable.
- The key is sent in the ``Authorization: Bearer`` header, never in a logged URL.
- Every call returns a :class:`CallRecord` with the redacted request, status, timings and body.
- Basic plan is documented at 5 calls/minute; ``min_interval_s`` enforces spacing.

Endpoint paths are taken from https://massive.com/docs (accessed 2026-12-16). Authentication
was not described on the pages read; Bearer-header auth is the Polygon convention and is
itself something the smoke test verifies.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

BASE_URL = "https://api.massive.com"
ENV_KEY = "MARKETPULSE_MASSIVE_API_KEY"
_SECRET_PARAMS = {"apikey", "api_key", "token", "key"}


class MissingCredentials(RuntimeError):
    pass


def redact_url(url: str) -> str:
    """Remove any credential-like query parameter from a URL before logging it."""
    parts = urllib.parse.urlsplit(url)
    q = [(k, v if k.lower() not in _SECRET_PARAMS else "REDACTED")
         for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)]
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(q)))


@dataclass
class CallRecord:
    name: str
    url: str                      # redacted
    requested_at_utc: str
    received_at_utc: str | None = None
    elapsed_ms: float | None = None
    http_status: int | None = None
    request_id: str | None = None
    api_status: str | None = None
    error: str | None = None
    body: Any = field(default=None, repr=False)

    def summary(self) -> dict[str, Any]:
        d = {k: v for k, v in self.__dict__.items() if k != "body"}
        if isinstance(self.body, dict):
            d["top_level_keys"] = sorted(self.body)
            res = self.body.get("results")
            d["n_results"] = len(res) if isinstance(res, list) else (1 if isinstance(res, dict) else 0)
            d["has_next_url"] = bool(self.body.get("next_url"))
        return d


Transport = Callable[[urllib.request.Request, float], tuple[int, bytes]]


def _urllib_transport(req: urllib.request.Request, timeout: float) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class MassiveClient:
    def __init__(self, api_key: str | None = None, min_interval_s: float = 12.5,
                 transport: Transport = _urllib_transport, timeout_s: float = 30.0) -> None:
        key = api_key if api_key is not None else os.environ.get(ENV_KEY)
        if not key:
            raise MissingCredentials(f"{ENV_KEY} is not set")
        self._key = key
        self.min_interval_s = min_interval_s
        self._transport = transport
        self._timeout = timeout_s
        self._last_call = 0.0

    def _get(self, name: str, url: str) -> CallRecord:
        wait = self.min_interval_s - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        rec = CallRecord(name=name, url=redact_url(url), requested_at_utc=_now())
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self._key}",
                                                   "User-Agent": "marketpulse-phase1-smoke/0.1"})
        t0 = time.monotonic()
        try:
            status, raw = self._transport(req, self._timeout)
        except Exception as exc:  # network failure is recorded, not hidden
            rec.error = f"{type(exc).__name__}: {str(exc)[:300]}"
            return rec
        finally:
            self._last_call = time.monotonic()
        rec.elapsed_ms = round((time.monotonic() - t0) * 1000, 1)
        rec.received_at_utc = _now()
        rec.http_status = status
        try:
            rec.body = json.loads(raw)
        except ValueError:
            rec.error = "non_json_body"
            rec.body = raw[:300].decode("utf-8", "replace")
            return rec
        if isinstance(rec.body, dict):
            rec.request_id = rec.body.get("request_id")
            rec.api_status = rec.body.get("status")
            if "error" in rec.body:
                rec.error = str(rec.body["error"])[:300]
        if self._key in json.dumps(rec.summary()):
            raise RuntimeError("credential leaked into call record")  # defensive
        return rec

    def url(self, path: str, **params: Any) -> str:
        q = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        return f"{BASE_URL}{path}" + (f"?{q}" if q else "")

    # --- endpoints (paths per massive.com/docs, 2026-12-16) ---
    def daily_aggs(self, ticker: str, start: str, end: str, adjusted: bool) -> CallRecord:
        return self._get(f"aggs:{ticker}:{'adj' if adjusted else 'raw'}",
                         self.url(f"/v2/aggs/ticker/{ticker}/range/1/day/{start}/{end}",
                                  adjusted=str(adjusted).lower(), sort="asc", limit=50000))

    def splits(self, ticker: str) -> CallRecord:
        return self._get(f"splits:{ticker}", self.url("/stocks/v1/splits", ticker=ticker, limit=1000))

    def dividends(self, ticker: str) -> CallRecord:
        return self._get(f"dividends:{ticker}", self.url("/stocks/v1/dividends", ticker=ticker, limit=1000))

    def ticker_overview(self, ticker: str) -> CallRecord:
        return self._get(f"overview:{ticker}", self.url(f"/v3/reference/tickers/{ticker}"))

    def ticker_events(self, ticker: str) -> CallRecord:
        return self._get(f"events:{ticker}", self.url(f"/vX/reference/tickers/{ticker}/events"))

    def news(self, ticker: str | None, gte: str | None, lte: str | None, limit: int = 1000,
             order: str = "asc") -> CallRecord:
        return self._get(f"news:{ticker}", self.url("/v2/reference/news", ticker=ticker,
                                                    **{"published_utc.gte": gte, "published_utc.lte": lte},
                                                    order=order, sort="published_utc", limit=limit))

    def follow(self, name: str, next_url: str) -> CallRecord:
        return self._get(name, next_url)
