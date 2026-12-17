"""Phase 8a Streamlit pages (AppTest), with the HTTP client pointed at the fixture API in-process."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from dashlib.client import ApiClient

from marketpulse.api.app import create_app

APP = Path(__file__).resolve().parents[2] / "app"
PAGES = ["Home.py", "pages/1_Equity_Detail.py", "pages/2_Watchlist.py", "pages/3_Historical_Replay.py",
         "pages/4_Model_Reliability.py", "pages/5_Data_and_Limits.py"]


@pytest.fixture(scope="module")
def api(fixture_store: Path) -> ApiClient:
    return ApiClient(http=TestClient(create_app(fixture_store)))


@pytest.fixture(autouse=True)
def _watchlist(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MARKETPULSE_WATCHLIST_PATH", str(tmp_path / "watchlist.json"))


def run(api: ApiClient, page: str, origin: date, sid: str = "SEC-A") -> AppTest:
    at = AppTest.from_file(str(APP / page), default_timeout=60)
    at.session_state["api_client"] = api
    at.session_state["mp_origin"] = origin
    at.session_state["mp_sid"] = sid
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def text(at: AppTest) -> str:
    parts = [m.value for m in at.markdown] + [c.value for c in at.caption] + [w.value for w in at.warning]
    parts += [i.value for i in at.info] + [h.value for h in at.header] + [s.value for s in at.subheader]
    return "\n".join(str(p) for p in parts)


@pytest.mark.parametrize("page", PAGES)
def test_every_page_renders_with_replay_banner(api: ApiClient, page: str) -> None:
    at = run(api, page, date(2022, 12, 1))
    banner = at.warning[0].value
    assert "Historical replay" in banner and "Not a current forecast" in banner and "2022-12-30" in banner
    assert "confidence score" not in text(at).lower()


def test_home_shows_four_separate_cards(api: ApiClient) -> None:
    t = text(run(api, "Home.py", date(2022, 12, 1)))
    for title in ("Expected intraday range", "Expected overnight gap size", "Unusual-range probability",
                  "Unusual-gap probability"):
        assert t.count(title) == 1, title
    assert t.count("Model `") == 4


def test_unavailable_card_shows_no_number(api: ApiClient) -> None:
    at = run(api, "Home.py", date(2021, 6, 1))
    md = [m.value for m in at.markdown]
    i = next(k for k, v in enumerate(md) if v.startswith("**Expected intraday range**"))
    assert ":red-badge[Unavailable]" in md[i] and md[i + 1] == "### No forecast"
    assert any("insufficient_history" in c.value for c in at.caption)


def test_degraded_card_on_early_close_target(api: ApiClient) -> None:
    t = text(run(api, "Home.py", date(2021, 11, 24)))
    assert ":orange-badge[Degraded]" in t and "target_session_early_close" in t


def test_date_picker_cannot_go_past_visible(api: ApiClient) -> None:
    at = run(api, "Home.py", date(2022, 12, 1))
    assert at.sidebar.date_input[0].max == date(2022, 12, 30)


def test_replay_hides_outcome_until_revealed(api: ApiClient) -> None:
    at = run(api, "pages/3_Historical_Replay.py", date(2022, 12, 20))
    assert "Hidden" in text(at) and len(at.dataframe) == 1  # only the news table
    at.toggle(key="reveal").set_value(True).run()
    assert not at.exception
    assert len(at.dataframe) == 2 and "Hidden" not in text(at)


def test_replay_at_boundary_withholds_outcome(api: ApiClient) -> None:
    at = run(api, "pages/3_Historical_Replay.py", date(2022, 12, 30))
    at.toggle(key="reveal").set_value(True).run()
    assert any("Withheld" in w.value for w in at.warning)


def test_news_is_context_only(api: ApiClient) -> None:
    at = run(api, "pages/1_Equity_Detail.py", date(2022, 12, 28))
    assert "Context only" in text(at)
    news = next(d.value for d in at.dataframe if "used_in_forecast" in d.value.columns)
    assert not news["used_in_forecast"].any() and "body" not in news.columns


def test_watchlist_persists(api: ApiClient, tmp_path: Path) -> None:
    at = run(api, "pages/2_Watchlist.py", date(2022, 12, 1))
    at.multiselect[0].set_value(["SEC-A", "SEC-B"]).run()
    at.button[0].click().run()
    assert (tmp_path / "watchlist.json").read_text(encoding="utf-8") == '["SEC-A", "SEC-B"]'
    df = at.dataframe[0].value
    assert len(df) == 2 and df["security"].notna().all() and "range %" in df.columns and "gap %" in df.columns


def test_unreachable_api_shows_error_not_crash() -> None:
    import httpx

    at = AppTest.from_file(str(APP / "Home.py"), default_timeout=30)
    at.session_state["api_client"] = ApiClient(http=httpx.Client(base_url="http://127.0.0.1:9", timeout=0.5))
    at.run()
    assert not at.exception and at.error and "not reachable" in at.error[0].value
