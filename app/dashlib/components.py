"""Shared Streamlit components.

UI rules (PRD §11): range and gap are never combined; there is no composite confidence score; every card names
its model and version; an Unavailable card shows no number. Colours: forecast = categorical slot 1 (blue),
realised = slot 2 (orange); status colours only for status chips, always with a text label.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import altair as alt
import pandas as pd
import streamlit as st

from dashlib.client import ApiClient, ApiError

FORECAST_C, REALISED_C, EVENT_C = "#257de0", "#f47230", "#ec4647"
FIRST_SESSION = date(2010, 1, 4)
STATUS_BADGE = {"Valid": ":green-badge[Valid]", "Degraded": ":orange-badge[Degraded]",
                "Unavailable": ":red-badge[Unavailable]"}
CARD_TEXT = {
    "RANGE_CONT": ("Expected intraday range", "High/low range of the target session, as % (exp(ln H/L) − 1)."),
    "GAP_CONT": ("Expected overnight gap size", "|open / previous close − 1| at the target session, as %."),
    "RANGE_EVENT": ("Unusual-range probability", "P(range exceeds this security's rolling p90 threshold)."),
    "GAP_EVENT": ("Unusual-gap probability", "P(gap size exceeds this security's rolling p90 threshold)."),
}


def get_client() -> ApiClient:
    c = st.session_state.get("api_client")
    if c is None:
        c = ApiClient()
        st.session_state["api_client"] = c
    return c  # type: ignore[no-any-return]


def show_error(e: ApiError) -> None:
    if e.status == 409:
        st.warning(f"Withheld: {e.detail}. Data after the visible boundary stays hidden until the Phase 5 test unlock.")
    elif e.status == 404:
        st.info(f"Not available: {e.detail}")
    elif e.status == 0:
        st.error(e.detail)
    else:
        st.error(f"API error {e.status} ({e.error}): {e.detail}")


def page_setup(title: str) -> tuple[ApiClient, dict[str, Any]]:
    st.set_page_config(page_title=f"MarketPulse · {title}", layout="wide")
    client = get_client()
    try:
        health = client.health()
    except ApiError as e:
        st.title(title)
        show_error(e)
        st.stop()
    banner(health)
    st.title(title)
    return client, health


def banner(h: dict[str, Any]) -> None:
    st.warning(
        f"**Historical replay. Not a current forecast. Research use only; not advice.** "
        f"Universe `{h['data']['universe_version']}` (survivorship caveat). "
        f"Data visible through **{h['visible_until']}**; later data is withheld (D-048).",
    )
    with st.expander("Caveats that apply to every number on this page"):
        for c in h["caveats"]:
            st.markdown(f"- {c}")
        st.caption(f"Evidence: {h['evidence_status']} · store `{h['store_id']}`")


def visible_until(h: dict[str, Any]) -> date:
    return date.fromisoformat(h["visible_until"])


def pick_origin(h: dict[str, Any], key: str = "mp_origin") -> date:
    vu = visible_until(h)
    default = st.session_state.get(key, vu)
    d: date = st.sidebar.date_input("Forecast origin (session T)", value=min(default, vu), min_value=FIRST_SESSION,
                                    max_value=vu, key=f"{key}_widget",
                                    help="Forecasts use information available at the 20:00 New York cutoff of T.")
    st.session_state[key] = d
    return d


def pick_security(client: ApiClient, as_of: date, key: str = "mp_sid") -> str | None:
    try:
        secs = client.securities(as_of)["data"]
    except ApiError as e:
        show_error(e)
        return None
    if not secs:
        st.sidebar.info(f"No universe members on {as_of}.")
        return None
    ids = [s["security_id"] for s in secs]
    labels = {s["security_id"]: f"{s['ticker']}  ({s['security_id']}, rank {s['rank']})" for s in secs}
    cur = st.session_state.get(key, "AAPL#0")
    sid: str = st.sidebar.selectbox("Security (universe members on that date)", ids,
                                    index=ids.index(cur) if cur in ids else 0, format_func=labels.__getitem__,
                                    key=f"{key}_widget")
    st.session_state[key] = sid
    return sid


def fmt_pct(v: float | None, digits: int = 2) -> str:
    return "n/a" if v is None else f"{v:.{digits}f} %"


def risk_card(card: dict[str, Any]) -> None:
    title, help_text = CARD_TEXT[card["task"]]
    with st.container(border=True):
        st.markdown(f"**{title}**  {STATUS_BADGE[card['status']]}", help=help_text)
        if card["status"] == "Unavailable":
            st.markdown("### No forecast")
            st.caption("Reason: " + ", ".join(card["reasons"]))
        else:
            st.markdown(f"### {card['value_display']:.2f} %")
            if card["reasons"]:
                st.caption("Warnings: " + ", ".join(card["reasons"]))
        if card.get("event_threshold_pct") is not None:
            noun = "range" if card["task"] == "RANGE_EVENT" else "gap"
            st.caption(f"Event = {noun} above {card['event_threshold_pct']:.2f} % (rolling p90 threshold).")
        st.caption(f"Model `{card['model']}` · version `{card['model_version']}`")
        ctx = [f"{c['model']}: {fmt_pct(c['value_display'])}" for c in card.get("context", [])]
        if ctx:
            st.caption("Reference models: " + " · ".join(ctx))


def forecast_cards(fc: dict[str, Any]) -> None:
    d = fc["data"]
    st.markdown(f"Origin **{d['origin']}** → target session **{d['target_session']}** · cutoff "
                f"`{d['forecast_cutoff_utc']}` UTC · origin bar availability `{d['origin_bar_availability']}`")
    cards = {c["task"]: c for c in d["cards"]}
    st.subheader("Size forecasts")
    c1, c2 = st.columns(2)
    with c1:
        risk_card(cards["RANGE_CONT"])
    with c2:
        risk_card(cards["GAP_CONT"])
    st.subheader("Unusual-event probabilities")
    c3, c4 = st.columns(2)
    with c3:
        risk_card(cards["RANGE_EVENT"])
    with c4:
        risk_card(cards["GAP_EVENT"])


def forecast_vs_realised(points: list[dict[str, Any]], fkey: str, rkey: str, title: str) -> alt.Chart | None:
    df = pd.DataFrame(points)
    if df.empty:
        return None
    df["target"] = pd.to_datetime(df["target"])
    long = pd.concat([
        pd.DataFrame({"target": df["target"], "series": "Forecast", "value": df[fkey]}),
        pd.DataFrame({"target": df["target"], "series": "Realised", "value": df[rkey]}),
    ]).dropna()
    return (alt.Chart(long, title=title).mark_line(strokeWidth=2).encode(
        x=alt.X("target:T", title="Target session"),
        y=alt.Y("value:Q", title="%"),
        color=alt.Color("series:N", scale=alt.Scale(domain=["Forecast", "Realised"], range=[FORECAST_C, REALISED_C]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("target:T"), "series:N", alt.Tooltip("value:Q", format=".2f")],
    ).properties(height=260))


def event_chart(points: list[dict[str, Any]], pkey: str, ekey: str, title: str) -> alt.Chart | None:
    df = pd.DataFrame(points)
    if df.empty:
        return None
    df["target"] = pd.to_datetime(df["target"])
    line = alt.Chart(df.dropna(subset=[pkey])).mark_line(strokeWidth=2, color=FORECAST_C).encode(
        x=alt.X("target:T", title="Target session"), y=alt.Y(f"{pkey}:Q", title="Event probability %"),
        tooltip=[alt.Tooltip("target:T"), alt.Tooltip(f"{pkey}:Q", format=".1f", title="P %")])
    ev = df[df[ekey] == 1.0]
    pts = alt.Chart(ev).mark_point(shape="triangle-up", size=64, filled=True, color=EVENT_C).encode(
        x="target:T", y=f"{pkey}:Q", tooltip=[alt.Tooltip("target:T", title="Event occurred")])
    return (line + pts).properties(title=f"{title} (▲ = event occurred)", height=220)


def price_chart(bars: list[dict[str, Any]], ticker: str) -> alt.Chart | None:
    df = pd.DataFrame(bars)
    if df.empty:
        return None
    df["session_date"] = pd.to_datetime(df["session_date"])
    base = alt.Chart(df).encode(x=alt.X("session_date:T", title="Session"))
    band = base.mark_area(opacity=0.25, color=FORECAST_C).encode(
        y=alt.Y("low_split:Q", title=f"{ticker} price (split-adjusted)", scale=alt.Scale(zero=False)), y2="high_split:Q")
    close = base.mark_line(strokeWidth=2, color=FORECAST_C).encode(
        y="close_split:Q", tooltip=[alt.Tooltip("session_date:T"), alt.Tooltip("open_split:Q", format=".2f"),
                                    alt.Tooltip("high_split:Q", format=".2f"), alt.Tooltip("low_split:Q", format=".2f"),
                                    alt.Tooltip("close_split:Q", format=".2f")])
    return (band + close).properties(title="Close with daily high-low band", height=260)


def news_table(n: dict[str, Any]) -> None:
    d = n["data"]
    st.caption(f"Headlines eligible at origin {d['origin']} under the date-only lag rule, window from {d['window_start']}: "
               f"{d['articles']} articles, {d['distinct_events']} distinct events. **Context only: no Phase 4 model uses "
               f"news.** Source: FNSPID (CC BY-NC 4.0), headline, publisher, date and link only.")
    if not d["items"]:
        st.info("No eligible headlines in this window. FNSPID coverage is sparse and uneven by ticker and year.")
        return
    df = pd.DataFrame(d["items"])[["source_date", "eligible_origin_session", "title", "publisher", "timestamp_class",
                                   "url", "used_in_forecast"]]
    st.dataframe(df, hide_index=True, column_config={"url": st.column_config.LinkColumn("link")})


def history_window(end: date, sessions_back_days: int = 365) -> tuple[date, date]:
    return max(FIRST_SESSION, end - timedelta(days=sessions_back_days)), end
