"""MarketPulse dashboard: Overview (historical replay, Phase 8a)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from dashlib.client import ApiError  # noqa: E402
from dashlib.components import forecast_cards, page_setup, pick_origin, pick_security, show_error  # noqa: E402

client, health = page_setup("Overview")
origin = pick_origin(health)
sid = pick_security(client, origin)
if sid is None:
    st.stop()

try:
    fc = client.forecast(sid, origin)
except ApiError as e:
    show_error(e)
    st.caption("Pick a trading session on which the security was a universe member.")
    st.stop()

st.header(f"{fc['data']['ticker']} · forecasts for {fc['data']['target_session']}")
forecast_cards(fc)

st.subheader("Data freshness")
st.markdown(
    f"- Replayed date: **{origin}**; inputs are those available at the cutoff `{fc['data']['forecast_cutoff_utc']}` UTC.\n"
    f"- Daily bars come from the FNSPID price archive; their finalisation time is unverified "
    f"(`{fc['data']['origin_bar_availability']}`).\n"
    f"- Event thresholds: `{fc['data']['threshold_policy']}`, computed from sessions before the origin only."
)

st.subheader("Recent reliability for this security")
try:
    rel = client.reliability(sid, as_of=origin)["data"]
    st.caption(f"{rel['scope']}. Lower is better. Descriptive only; not a significance test.")
    rows = [{"task": t["task"], "metric": t["metric"], "model": m["model"],
             "role": "primary" if m["model"] == t["primary"] else "reference", "loss": m["loss"], "n": m["n"]}
            for t in rel["tasks"] for m in t["models"]]
    st.dataframe(pd.DataFrame(rows), hide_index=True, column_config={"loss": st.column_config.NumberColumn(format="%.5f")})
except ApiError as e:
    show_error(e)
