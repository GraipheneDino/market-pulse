"""Response envelope for the read-only MarketPulse API (PRD §12.5, D-021)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class Envelope(BaseModel):
    mode: str
    as_of: str | None
    visible_until: str
    evidence_status: str
    store_id: str
    caveats: list[str]
    data: Any


class ErrorBody(BaseModel):
    error: str
    detail: str
    visible_until: str | None = None
