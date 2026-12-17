"""Historical replay: what was knowable at the cutoff, the forecast, and (only on request) what happened."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from dashlib.client import ApiError  # noqa: E402
from dashlib.components import (  # noqa: E402
    fmt_pct, forecast_cards, news_table, page_setup, pick_origin, pick_security, price_chart, show_error,
)

client, health = page_setup("Historical replay")
origin = pick_origin(health)
sid = pick_security(client, origin)
if sid is None:
    st.stop()

try:
    rp = client.replay(sid, origin)
except ApiError as e:
    show_error(e)
    st.stop()
d = rp["data"]

st.header(f"1 · Information available at the cutoff ({d['cutoff_utc']} UTC)")
st.caption("Only bars up to session T and headlines eligible by T are shown here.")
ticker = d["forecast"]["ticker"]
ch = price_chart(d["bars"], ticker)
if ch is not None:
    st.altair_chart(ch, width="stretch")
news_table({"data": d["news"]})

st.header("2 · Forecast")
forecast_cards({"data": d["forecast"]})

st.header(f"3 · Outcome (revealed after target session {d['target_session']})")
if st.toggle("Reveal the outcome", value=False, key="reveal"):
    try:
        o = client.outcome(sid, origin)["data"]
    except ApiError as e:
        show_error(e)
        st.stop()
    if not o["available"]:
        st.info(f"No realised outcome: {o['reason']}")
    else:
        cards = {c["task"]: c for c in d["forecast"]["cards"]}
        st.dataframe(pd.DataFrame([
            {"quantity": "Intraday range %", "forecast": fmt_pct(cards["RANGE_CONT"]["value_display"]),
             "realised": fmt_pct(o["range_realised_pct"])},
            {"quantity": "Overnight gap size %", "forecast": fmt_pct(cards["GAP_CONT"]["value_display"]),
             "realised": fmt_pct(o["gap_realised_pct"])},
            {"quantity": "Unusual range event", "forecast": fmt_pct(cards["RANGE_EVENT"]["value_display"], 1) + " probability",
             "realised": {1.0: "occurred", 0.0: "did not occur"}.get(o["range_event"], "n/a")},
            {"quantity": "Unusual gap event", "forecast": fmt_pct(cards["GAP_EVENT"]["value_display"], 1) + " probability",
             "realised": {1.0: "occurred", 0.0: "did not occur"}.get(o["gap_event"], "n/a")},
        ]), hide_index=True)
        st.caption(f"Signed gap: {fmt_pct(o['gap_signed_pct'])}. One outcome says nothing about forecast quality; "
                   "see Model reliability for aggregate evidence.")
else:
    st.caption("Hidden. Toggle to reveal what happened after the forecast was made.")
