"""Equity detail: price, range and gap history (forecast vs realised), events, news context, data quality."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from dashlib.client import ApiError  # noqa: E402
from dashlib.components import (  # noqa: E402
    event_chart, forecast_vs_realised, history_window, news_table, page_setup, pick_origin, pick_security, price_chart,
    show_error,
)

client, health = page_setup("Equity detail")
origin = pick_origin(health)
sid = pick_security(client, origin)
if sid is None:
    st.stop()
days = st.sidebar.slider("History window (calendar days before origin)", 60, 1100, 365, step=30)
start, end = history_window(origin, days)

try:
    mk = client.market(sid, start, end)["data"]
    ticker = mk["bars"][-1]["ticker"] if mk["bars"] else sid
    st.header(f"{ticker} · {start} to {end}")
    ch = price_chart(mk["bars"], ticker)
    if ch is not None:
        st.altair_chart(ch, width="stretch")
except ApiError as e:
    show_error(e)
    mk = {"bars": []}

try:
    hist = client.history(sid, start, end)["data"]
    pts = hist["points"]
    st.caption(f"Primary models: {', '.join(f'{k} = {v}' for k, v in hist['models'].items())}. "
               "Realised values appear only for target sessions within the visible boundary.")
    tab_r, tab_g = st.tabs(["Intraday range", "Overnight gap"])
    with tab_r:
        for ch in (forecast_vs_realised(pts, "range_forecast_pct", "range_realised_pct", "Intraday range: forecast vs realised"),
                   event_chart(pts, "range_event_p_pct", "range_event_realised", "Unusual-range probability")):
            if ch is not None:
                st.altair_chart(ch, width="stretch")
    with tab_g:
        for ch in (forecast_vs_realised(pts, "gap_forecast_pct", "gap_realised_pct", "Overnight gap size: forecast vs realised"),
                   event_chart(pts, "gap_event_p_pct", "gap_event_realised", "Unusual-gap probability")):
            if ch is not None:
                st.altair_chart(ch, width="stretch")
    with st.expander("Table view of the history"):
        st.dataframe(pd.DataFrame(pts), hide_index=True)
except ApiError as e:
    show_error(e)

st.subheader("News context at the origin")
try:
    news_table(client.news(sid, origin))
except ApiError as e:
    show_error(e)

st.subheader("Per-security reliability")
try:
    rel = client.reliability(sid, as_of=origin)["data"]
    st.caption(rel["scope"])
    st.dataframe(pd.DataFrame([{"task": t["task"], "metric": t["metric"], **m} for t in rel["tasks"] for m in t["models"]]),
                 hide_index=True)
except ApiError as e:
    show_error(e)

st.subheader("Data-quality flags in this window")
if mk["bars"]:
    b = pd.DataFrame(mk["bars"])
    st.dataframe(pd.DataFrame([
        {"flag": "Bars with unverified split adjustment", "sessions": int((~b["adjustment_verified"].astype(bool)).sum())},
        {"flag": "Basis breaks (price-series seam) before session", "sessions": int(b["basis_break_before"].astype(bool).sum())},
        {"flag": "Inferred dividend ex-dates", "sessions": int(b["dividend_ex"].astype(bool).sum())},
    ]), hide_index=True)
