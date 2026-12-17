"""Watchlist: the four forecasts for several securities at one origin. Persisted locally (gitignored)."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from dashlib.client import ApiError  # noqa: E402
from dashlib.components import page_setup, pick_origin, show_error  # noqa: E402

MAX = 12
PATH = Path(os.environ.get("MARKETPULSE_WATCHLIST_PATH", "data/dashboard/watchlist.json"))


def load() -> list[str]:
    try:
        return [str(x) for x in json.loads(PATH.read_text(encoding="utf-8"))][:MAX]
    except (OSError, ValueError):
        return ["AAPL#0", "MSFT#0", "JPM#0"]


client, health = page_setup("Watchlist")
origin = pick_origin(health)
try:
    secs = client.securities(origin)["data"]
except ApiError as e:
    show_error(e)
    st.stop()
labels = {s["security_id"]: s["ticker"] for s in secs}
saved = load()
chosen = st.multiselect(f"Securities (up to {MAX}; members on {origin})", list(labels),
                        default=[s for s in saved if s in labels], max_selections=MAX,
                        format_func=lambda s: f"{labels[s]} ({s})")
if st.button("Save watchlist"):
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps(chosen), encoding="utf-8")
    st.success(f"Saved {len(chosen)} securities to {PATH}")
missing = [s for s in saved if s not in labels]
if missing:
    st.caption(f"Not universe members on {origin}: {', '.join(missing)}")

rows = []
for sid in chosen:
    try:
        d = client.forecast(sid, origin)["data"]
    except ApiError as e:
        rows.append({"security": labels[sid], "note": e.detail})
        continue
    row: dict[str, object] = {"security": d["ticker"], "target": d["target_session"]}
    for c in d["cards"]:
        short = {"RANGE_CONT": "range %", "GAP_CONT": "gap %", "RANGE_EVENT": "P(unusual range) %",
                 "GAP_EVENT": "P(unusual gap) %"}[c["task"]]
        row[short] = None if c["status"] == "Unavailable" else round(c["value_display"], 2)
        row[f"{short} status"] = c["status"]
    rows.append(row)
if rows:
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.caption("Range and gap are separate forecasts and are not combined. Empty cell = Unavailable (no forecast).")
