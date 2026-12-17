"""HTTP client for the read-only MarketPulse API. The UI never reads storage directly (D-021)."""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import quote

import httpx

DEFAULT_URL = "http://127.0.0.1:8765"


class ApiError(Exception):
    def __init__(self, status: int, error: str, detail: str) -> None:
        super().__init__(f"{status} {error}: {detail}")
        self.status, self.error, self.detail = status, error, detail


class ApiClient:
    def __init__(self, base_url: str | None = None, http: httpx.Client | None = None, timeout: float = 30.0) -> None:
        self.http = http or httpx.Client(base_url=base_url or os.environ.get("MARKETPULSE_API_URL", DEFAULT_URL),
                                         timeout=timeout)

    def _get(self, path: str, **params: Any) -> dict[str, Any]:
        p = {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in params.items() if v is not None}
        try:
            r = self.http.get(f"/api/v1{path}", params=p)
        except httpx.HTTPError as e:
            raise ApiError(0, "unreachable", f"API not reachable ({e}). Start it with scripts/phase8/run_dashboard.py") from e
        if r.status_code != 200:
            try:
                j = r.json()
                err = j.get("error", "http_error")
                det = j.get("detail", r.text)
            except ValueError:
                err, det = "http_error", r.text
            raise ApiError(r.status_code, err, det if isinstance(det, str) else str(det))
        out: dict[str, Any] = r.json()
        return out

    @staticmethod
    def _sid(security_id: str) -> str:
        return quote(security_id, safe="")

    def health(self) -> dict[str, Any]:
        return self._get("/system/health")

    def securities(self, as_of: Any) -> dict[str, Any]:
        return self._get("/securities", as_of=as_of)

    def forecast(self, sid: str, origin: Any) -> dict[str, Any]:
        return self._get(f"/forecast/{self._sid(sid)}", origin=origin)

    def history(self, sid: str, start: Any, end: Any) -> dict[str, Any]:
        return self._get(f"/forecast/{self._sid(sid)}/history", start=start, end=end)

    def risk(self, sid: str, origin: Any) -> dict[str, Any]:
        return self._get(f"/risk/{self._sid(sid)}", origin=origin)

    def news(self, sid: str, origin: Any, window: int | None = None) -> dict[str, Any]:
        return self._get(f"/news/{self._sid(sid)}", origin=origin, window=window)

    def market(self, sid: str, start: Any, end: Any) -> dict[str, Any]:
        return self._get(f"/market/{self._sid(sid)}", start=start, end=end)

    def outcome(self, sid: str, origin: Any) -> dict[str, Any]:
        return self._get(f"/outcome/{self._sid(sid)}", origin=origin)

    def replay(self, sid: str, origin: Any) -> dict[str, Any]:
        return self._get(f"/replay/{self._sid(sid)}", origin=origin)

    def reliability(self, sid: str | None = None, as_of: Any = None) -> dict[str, Any]:
        return self._get("/reliability" if sid is None else f"/reliability/{self._sid(sid)}", as_of=as_of)
