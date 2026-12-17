"""Model reliability: Phase 4 published aggregate metrics, head-to-head comparisons and reliability tables."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from dashlib.client import ApiError  # noqa: E402
from dashlib.components import FORECAST_C, REALISED_C, page_setup, show_error  # noqa: E402

client, health = page_setup("Model reliability")
try:
    rel = client.reliability()["data"]
except ApiError as e:
    show_error(e)
    st.stop()
t = {k: pd.DataFrame(v) for k, v in rel["tables"].items()}
st.caption("Published Phase 4 baseline aggregates (run manifest in the store's inputs). Test-partition aggregates were "
           "published by the Phase 4 run; row-level test data stays hidden (D-048).")

parts = sorted(set().union(*[set(df["partition"]) for df in t.values() if "partition" in df]))
part = st.selectbox("Partition", parts, index=parts.index("validation") if "validation" in parts else 0)


def sub(name: str) -> pd.DataFrame:
    df = t.get(name, pd.DataFrame())
    return df[df["partition"] == part].drop(columns=["evidence_status"], errors="ignore") if not df.empty else df


st.subheader("Continuous tasks (MAE, log units)")
st.dataframe(sub("baseline_metrics_continuous"), hide_index=True)
st.subheader("Event tasks (Brier, log loss, PR-AUC)")
st.dataframe(sub("baseline_metrics_events"), hide_index=True)

st.subheader("Head-to-head against the reference model")
st.caption("Paired daily differences with block-bootstrap 95 % CIs; verdicts use the pre-registered δ margin.")
st.dataframe(pd.concat([sub("baseline_head_to_head_continuous"), sub("baseline_head_to_head_events")]), hide_index=True)

st.subheader("Reliability tables (equal-mass bins)")
st.caption("Descriptive only. This is not the Phase 7 calibration analysis.")
rt = sub("reliability_tables")
if not rt.empty:
    task = st.radio("Event task", sorted(rt["task"].unique()), horizontal=True)
    r = rt[rt["task"] == task]
    diag = alt.Chart(pd.DataFrame({"x": [0, r["mean_p"].max()], "y": [0, r["mean_p"].max()]})).mark_line(
        strokeDash=[4, 4], color="#999999").encode(x="x:Q", y="y:Q")
    models = sorted(r["model"].unique())
    pts = alt.Chart(r).mark_line(point=alt.OverlayMarkDef(size=64), strokeWidth=2).encode(
        x=alt.X("mean_p:Q", title="Mean forecast probability"), y=alt.Y("event_rate:Q", title="Observed event rate"),
        color=alt.Color("model:N", scale=alt.Scale(domain=models, range=[FORECAST_C, REALISED_C][: len(models)]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=["model", "bin", "n", alt.Tooltip("mean_p:Q", format=".3f"), alt.Tooltip("event_rate:Q", format=".3f")])
    st.altair_chart(alt.layer(diag, pts).properties(height=320, title="Dashed line = perfect reliability"),
                    width="stretch")
    st.dataframe(r, hide_index=True)

st.subheader("Coverage and exclusions")
st.dataframe(sub("coverage_and_exclusions"), hide_index=True)
