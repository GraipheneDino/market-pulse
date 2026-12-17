"""Phase 8a API contract: envelope, status codes, and no date beyond visible_until in any response."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from serving_support import FIXTURE_VISIBLE, late_dates

from marketpulse.api.app import create_app

V = "/api/v1"
OK_URLS = [
    "/system/health", "/securities?as_of=2022-06-01", "/forecast/SEC-A?origin=2022-12-01",
    "/forecast/SEC-A/history?start=2021-01-01&end=2030-01-01", "/risk/SEC-A?origin=2022-12-01",
    "/news/SEC-A?origin=2022-12-28&window=10", "/market/SEC-A?start=2021-01-01&end=2030-01-01",
    "/outcome/SEC-A?origin=2022-12-01", "/replay/SEC-A?origin=2022-12-20", "/reliability",
    "/reliability/SEC-A?as_of=2022-12-30", "/reliability/SEC-A",
]


@pytest.fixture(scope="module", params=["clean", "leaky"])
def client(request: pytest.FixtureRequest, fixture_store: Path, leaky_store: Path) -> TestClient:
    return TestClient(create_app(fixture_store if request.param == "clean" else leaky_store))


@pytest.mark.parametrize("url", OK_URLS)
def test_ok_and_envelope_and_no_late_dates(client: TestClient, url: str) -> None:
    r = client.get(V + url)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["mode"] == "historical_replay" and j["visible_until"] == "2022-12-30"
    assert j["evidence_status"].startswith("SYNTHETIC") and j["caveats"]
    if url != "/reliability":  # published aggregate metrics keep their own partition dates (D-048)
        assert not late_dates(j["data"], FIXTURE_VISIBLE), url


def test_forecast_has_four_separate_cards(client: TestClient) -> None:
    d = client.get(f"{V}/forecast/SEC-A?origin=2022-12-01").json()["data"]
    assert len(d["cards"]) == 4 and len({c["task"] for c in d["cards"]}) == 4
    assert "confidence" not in str(d).lower()


@pytest.mark.parametrize("url,code", [
    ("/forecast/SEC-A?origin=2023-01-03", 409), ("/forecast/SEC-A/history?start=2023-02-01&end=2023-03-01", 409),
    ("/securities?as_of=2023-02-01", 409), ("/news/SEC-A?origin=2023-02-01", 409), ("/replay/SEC-A?origin=2023-02-01", 409),
    ("/outcome/SEC-A?origin=2022-12-30", 409), ("/risk/SEC-A?origin=2023-02-01", 409),
    ("/reliability/SEC-A?as_of=2023-02-01", 409),
    ("/forecast/SEC-A?origin=2022-13-01", 422), ("/forecast/SEC-A", 422), ("/news/SEC-A?origin=2022-12-01&window=0", 422),
    ("/forecast/NOPE?origin=2022-12-01", 404), ("/forecast/SEC-A?origin=2022-12-03", 404),
])
def test_error_codes(client: TestClient, url: str, code: int) -> None:
    r = client.get(V + url)
    assert r.status_code == code, r.text
    if code == 409:
        assert r.json()["error"] == "beyond_visible_until" and r.json()["visible_until"] == "2022-12-30"


def test_security_id_with_hash_is_url_encoded(fixture_store: Path) -> None:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))
    from dashlib.client import ApiClient

    assert ApiClient._sid("AAPL#0") == "AAPL%230"
    c = TestClient(create_app(fixture_store))
    assert c.get(f"{V}/forecast/AAPL%230?origin=2022-12-01").status_code == 404  # reaches the handler, not a fragment


def test_read_only(client: TestClient) -> None:
    assert client.post(f"{V}/forecast/SEC-A?origin=2022-12-01").status_code == 405
    assert client.delete(f"{V}/system/health").status_code == 405


def _builder():  # type: ignore[no-untyped-def]
    import importlib.util

    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("bss", root / "scripts/phase8/build_serving_store.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_unlock_requires_phase5_preregistered_entry(tmp_path: Path) -> None:
    mod = _builder()
    log = tmp_path / "test_access_log.jsonl"
    assert not mod.phase5_unlocked(log)
    log.write_text('{"event": "unlock"}\nnot json\n', encoding="utf-8")
    assert not mod.phase5_unlocked(log)
    log.write_text('{"utc": "2027-01-01T00:00:00+00:00", "revision": "abc", "preregistration_sha256": "f00"}\n',
                   encoding="utf-8")
    assert mod.phase5_unlocked(log)


def test_unlock_cli_refuses_with_exit_3(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    mod = _builder()
    monkeypatch.setattr(mod, "PHASE5_LOG", tmp_path / "absent.jsonl")
    monkeypatch.setattr(mod, "UNLOCK_LOG", tmp_path / "unlock_log.jsonl")
    monkeypatch.setattr(mod, "build_store", lambda **_: pytest.fail("must refuse before building"))
    assert mod.main(["--unlock-test"]) == 3
    assert not (tmp_path / "unlock_log.jsonl").exists()
