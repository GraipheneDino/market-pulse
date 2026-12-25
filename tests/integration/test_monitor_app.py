"""Live project monitor (Streamlit AppTest): every view renders on the repository and on an empty repository."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[2] / "app" / "monitor" / "Monitor.py"
VIEWS = ["Overview", "Live jobs", "Pipeline", "To-do", "Results", "Test results", "Decisions", "Git & environment"]


@pytest.fixture(autouse=True)
def _no_probes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MARKETPULSE_MONITOR_PROBES", "0")


@pytest.mark.parametrize("view", VIEWS)
def test_view_renders_on_the_repository(view: str) -> None:
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.session_state["view"] = view
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.title[0].value.startswith("MarketPulse")


def test_views_render_on_an_empty_repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MARKETPULSE_MONITOR_ROOT", str(tmp_path))
    for view in VIEWS:
        at = AppTest.from_file(str(APP), default_timeout=60)
        at.session_state["view"] = view
        at.run()
        assert not at.exception, (view, [e.value for e in at.exception])


def test_overview_never_claims_test_results_while_locked() -> None:
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.session_state["view"] = "Results"
    at.run()
    text = " ".join(m.value for m in at.markdown) + " ".join(i.value for i in at.info)
    assert "Test-window results stay hidden" in text or "joint test unlock is logged" in " ".join(s.value for s in at.success)


def test_test_results_view_shows_phases_5_to_7_after_the_unlock() -> None:
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.session_state["view"] = "Test results"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    heads = " ".join(h.value for h in at.subheader)
    assert "machine learning" in heads and "news" in heads and "reliable" in heads
    assert len(at.dataframe) >= 5


def test_test_results_view_is_locked_on_an_empty_repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MARKETPULSE_MONITOR_ROOT", str(tmp_path))
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.session_state["view"] = "Test results"
    at.run()
    assert not at.exception
    assert any("locked" in i.value for i in at.info)
    assert len(at.dataframe) == 0
