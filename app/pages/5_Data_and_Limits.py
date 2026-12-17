"""Data sources, licences, lineage, gate status and limitations."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from dashlib.components import page_setup  # noqa: E402

client, health = page_setup("Data and limits")
h = health["data"]

st.subheader("What this dashboard is")
st.markdown(
    "- A **historical replay** of statistical baseline forecasts (Phase 4) for next-session intraday range and "
    "overnight gap risk. It does not predict direction and gives no trading advice.\n"
    "- No live data source is connected (operational providers are undecided, D-022), so no current forecast exists.\n"
    f"- Everything dated after **{h['visible_until']}** is withheld until the Phase 5 test-window unlock (D-048)."
)

st.subheader("Sources and licences")
st.markdown(
    "- **FNSPID** (prices and news headlines), snapshot recorded in the Phase 3 lineage. Licence treated as "
    "CC BY-NC 4.0 (D-025): non-commercial research only, attribution, headlines only, never article bodies.\n"
    "- **XNYS calendar**: `exchange_calendars`.\n"
    "- Security classification: SEC EDGAR company metadata (universe filter, Phase 2)."
)

st.subheader("Lineage of this serving store")
st.dataframe(pd.DataFrame([{"input": k, "value": v} for k, v in h["inputs"].items()]), hide_index=True)
st.dataframe(pd.DataFrame([{"table": k, "rows": v} for k, v in h["tables"].items()]), hide_index=True)
st.caption(f"Store `{h['store_id']}` built {h['built_utc']} · universe `{h['universe_version']}`")
st.dataframe(pd.DataFrame([{"task": k, "primary": v["primary"], "reference models": ", ".join(v.get("context", []))}
                           for k, v in h["models"].items()]), hide_index=True)

st.subheader("Gate status")
st.markdown(
    "- Phase 1–3: CONDITIONAL GO for historical research (market-only and date-lagged news views; verified-time news NO-GO).\n"
    "- Phase 4: baselines run, CONDITIONAL GO. Phase 5 (ML) not started.\n"
    "- Several decisions were made by delegation on 2026-12-16 and are marked as such in the decision log."
)

st.subheader("Limitations")
for c in health["caveats"]:
    st.markdown(f"- {c}")
st.markdown(
    "- News coverage in FNSPID is sparse and uneven across tickers and years; an empty news panel is not evidence "
    "of no news.\n"
    "- Status **Degraded** marks an early-close target session or a ticker mapping that is not effective-dated. "
    "**Unavailable** means no forecast could be made (reason code shown); no number is displayed.\n"
    "- Per-security reliability uses short windows and is descriptive, not a significance test."
)
