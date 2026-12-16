import json
from pathlib import Path

import pytest

from marketpulse.providers.latency import FirstSeenStore, ObservedArticle, cutoff_completeness
from marketpulse.providers.massive import MassiveClient, MissingCredentials, redact_url

SECRET = "sk_test_DO_NOT_LOG_123"


def test_redact_url() -> None:
    u = redact_url(f"https://api.massive.com/v2/x?apiKey={SECRET}&limit=5")
    assert SECRET not in u and "REDACTED" in u and "limit=5" in u


def test_missing_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MARKETPULSE_MASSIVE_API_KEY", raising=False)
    with pytest.raises(MissingCredentials):
        MassiveClient()


def test_key_sent_in_header_not_url_and_not_recorded() -> None:
    seen: dict[str, object] = {}

    def fake(req, timeout):  # type: ignore[no-untyped-def]
        seen["url"] = req.full_url
        seen["auth"] = req.get_header("Authorization")
        return 200, json.dumps({"status": "OK", "request_id": "r1", "results": [{"o": 1}]}).encode()

    c = MassiveClient(api_key=SECRET, min_interval_s=0, transport=fake)
    rec = c.daily_aggs("AAPL", "2024-01-02", "2024-01-05", adjusted=False)
    assert SECRET not in str(seen["url"])
    assert seen["auth"] == f"Bearer {SECRET}"
    assert SECRET not in json.dumps(rec.summary())
    assert rec.http_status == 200 and rec.request_id == "r1" and rec.summary()["n_results"] == 1


def test_http_error_recorded_not_raised() -> None:
    c = MassiveClient(api_key=SECRET, min_interval_s=0,
                      transport=lambda r, t: (401, b'{"status":"ERROR","error":"bad key","request_id":"x"}'))
    rec = c.news("AAPL", None, None)
    assert rec.http_status == 401 and rec.error == "bad key"


def _art(aid: str, pub: str, seen: str, cut: str = "2026-12-17T01:00:00+00:00") -> ObservedArticle:
    return ObservedArticle("massive", aid, pub, seen, seen, cut, None, ("AAPL",))


def test_first_seen_store_keeps_first_observation(tmp_path: Path) -> None:
    s = FirstSeenStore(tmp_path / "obs.jsonl")
    assert s.add(_art("1", "2026-12-17T00:00:00+00:00", "2026-12-17T00:10:00+00:00"))
    assert not s.add(_art("1", "2026-12-17T00:00:00+00:00", "2026-12-17T02:00:00+00:00"))
    assert len((tmp_path / "obs.jsonl").read_text().splitlines()) == 1
    assert not FirstSeenStore(tmp_path / "obs.jsonl").add(_art("1", "x", "y"))  # survives reload


def test_cutoff_completeness() -> None:
    recs = [
        _art("1", "2026-12-17T00:00:00+00:00", "2026-12-17T00:30:00+00:00"),  # seen before cutoff
        _art("2", "2026-12-17T00:50:00+00:00", "2026-12-17T01:40:00+00:00"),  # published before, seen after
        _art("3", "2026-12-17T01:30:00+00:00", "2026-12-17T01:45:00+00:00"),  # published after cutoff
    ]
    r = cutoff_completeness(recs, "2026-12-17T01:00:00+00:00")
    assert (r.n_published_by_cutoff, r.n_observed_by_cutoff) == (2, 1)
    assert r.completeness == 0.5
    assert r.n_negative_latency == 0
