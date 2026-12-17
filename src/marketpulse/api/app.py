"""FastAPI app: read-only, historical-replay mode only. Bind to 127.0.0.1 (D-021).

Errors: 404 unknown security/origin, 422 malformed date (FastAPI validation), 409 date after visible_until (D-048).
"""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse

from marketpulse.api.schemas import Envelope
from marketpulse.serving import queries as q
from marketpulse.serving import replay
from marketpulse.serving.store import BeyondVisible, NotFound, ServingError, ServingStore

DEFAULT_DISPLAY = {"history_max_sessions": 760, "news_window_sessions": 5, "reliability_window_targets": 60,
                   "replay_bar_sessions": 60}


def default_store_path() -> Path:
    root = Path(os.environ.get("MARKETPULSE_SERVING_ROOT", "data/serving"))
    cur = root / "CURRENT"
    if not cur.is_file():
        raise ServingError(f"no CURRENT pointer in {root}; run scripts/phase8/build_serving_store.py")
    return root / cur.read_text(encoding="utf-8").strip()


def create_app(store_path: Path | None = None, display: dict[str, int] | None = None) -> FastAPI:
    store = ServingStore(store_path or default_store_path())
    if display is None and os.environ.get("MARKETPULSE_DASHBOARD_CONFIG"):
        import yaml

        cfg = yaml.safe_load(Path(os.environ["MARKETPULSE_DASHBOARD_CONFIG"]).read_text(encoding="utf-8"))
        display = {k: int(v) for k, v in (cfg.get("display") or {}).items() if k in DEFAULT_DISPLAY}
    disp = {**DEFAULT_DISPLAY, **(display or {})}
    m = store.manifest
    app = FastAPI(title="MarketPulse read-only API", version="v1",
                  description="Historical replay of Phase 4 baseline forecasts. Research use only; not advice.")
    app.state.store = store

    def env(data: Any, as_of: date | str | None) -> Envelope:
        return Envelope(mode=m["mode"], as_of=as_of.isoformat() if isinstance(as_of, date) else as_of,
                        visible_until=m["visible_until"], evidence_status=m["evidence_status"], store_id=m["store_id"],
                        caveats=m["caveats"], data=data)

    @app.exception_handler(BeyondVisible)
    async def _beyond(_: Request, e: BeyondVisible) -> JSONResponse:
        return JSONResponse(status_code=409, content={"error": "beyond_visible_until", "detail": str(e),
                                                      "visible_until": m["visible_until"]})

    @app.exception_handler(NotFound)
    async def _nf(_: Request, e: NotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content={"error": "not_found", "detail": str(e)})

    @app.exception_handler(ServingError)
    async def _se(_: Request, e: ServingError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"error": "store_error", "detail": str(e)})

    v1 = "/api/v1"

    @app.get(f"{v1}/system/health", response_model=Envelope)
    def health() -> Envelope:
        return env({**q.health(store), "display": disp}, None)

    @app.get(f"{v1}/securities", response_model=Envelope)
    def securities(as_of: date = Query(...)) -> Envelope:
        return env(q.list_securities(store, as_of), as_of)

    @app.get(f"{v1}/forecast/{{security_id}}", response_model=Envelope)
    def forecast(security_id: str, origin: date = Query(...)) -> Envelope:
        return env(q.forecast_cards(store, security_id, origin), origin)

    @app.get(f"{v1}/forecast/{{security_id}}/history", response_model=Envelope)
    def history(security_id: str, start: date = Query(...), end: date = Query(...)) -> Envelope:
        return env(q.history(store, security_id, start, end, disp["history_max_sessions"]), store.clamp(end))

    @app.get(f"{v1}/risk/{{security_id}}", response_model=Envelope)
    def risk(security_id: str, origin: date = Query(...)) -> Envelope:
        return env(q.risk(store, security_id, origin), origin)

    @app.get(f"{v1}/news/{{security_id}}", response_model=Envelope)
    def news(security_id: str, origin: date = Query(...), window: int | None = Query(None, ge=1, le=60)) -> Envelope:
        return env(q.news_at(store, security_id, origin, window or disp["news_window_sessions"]), origin)

    @app.get(f"{v1}/market/{{security_id}}", response_model=Envelope)
    def market(security_id: str, start: date = Query(...), end: date = Query(...)) -> Envelope:
        return env(q.market(store, security_id, start, end), store.clamp(end))

    @app.get(f"{v1}/outcome/{{security_id}}", response_model=Envelope)
    def outcome(security_id: str, origin: date = Query(...)) -> Envelope:
        return env(replay.outcome_after(store, security_id, origin), origin)

    @app.get(f"{v1}/replay/{{security_id}}", response_model=Envelope)
    def replay_inputs(security_id: str, origin: date = Query(...)) -> Envelope:
        return env(replay.inputs_at(store, security_id, origin, disp["replay_bar_sessions"],
                                    disp["news_window_sessions"]), origin)

    @app.get(f"{v1}/reliability", response_model=Envelope)
    def reliability_all() -> Envelope:
        return env(q.reliability(store, None, None, disp["reliability_window_targets"]), None)

    @app.get(f"{v1}/reliability/{{security_id}}", response_model=Envelope)
    def reliability_one(security_id: str, as_of: date | None = Query(None)) -> Envelope:
        if as_of is not None:
            store.check_date(as_of)
        return env(q.reliability(store, security_id, as_of, disp["reliability_window_targets"]),
                   as_of or store.visible_until)

    return app
