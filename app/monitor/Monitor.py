"""MarketPulse live project monitor (operator tool, D-054).

A read-only view of the research pipeline, refreshed automatically: running jobs with progress and a finish
estimate, pipeline and phase status, the to-do list, results so far (validation only until the joint unlock),
decisions, git and services. Everything comes from files in the repository; nothing is written.

    .venv/Scripts/python scripts/monitor/run_monitor.py        # http://127.0.0.1:8502
"""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime
from importlib import metadata
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from marketpulse.monitor import status as S  # noqa: E402

REPO = Path(os.environ.get("MARKETPULSE_MONITOR_ROOT", str(ROOT))).resolve()
PROBES = os.environ.get("MARKETPULSE_MONITOR_PROBES", "1") != "0"
BLUE, GREY, GRID = "#257de0", "#666666", "#e5e5e5"          # categorical slot 1, secondary text, recessive grid
VIEWS = ["Overview", "Live jobs", "Pipeline", "To-do", "Results", "Test results", "Decisions", "Git & environment"]
STAGE_BADGE = {"running": ":blue-badge[● Running]", "done": ":green-badge[✓ Done]", "failed": ":red-badge[✗ Failed]",
               "stopped": ":orange-badge[■ Stopped]", "waiting": ":gray-badge[○ Waiting]"}
TODO_ICON = {"done": "✅", "partial": "◐", "todo": "⬜"}


# ----------------------------------------------------------------------------- formatting
def ago(epoch: float | None, now: float) -> str:
    if epoch is None:
        return "—"
    d = max(now - epoch, 0)
    if d < 60:
        return f"{d:.0f} s ago"
    if d < 3600:
        return f"{d / 60:.0f} min ago"
    if d < 86400:
        return f"{d / 3600:.1f} h ago"
    return local(epoch, date=True)


def dur(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    s = int(seconds)
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60} min"
    return f"{s // 3600} h {s % 3600 // 60:02d} min"


def local(epoch: float | None, date: bool = False) -> str:
    if epoch is None:
        return "—"
    dt = datetime.fromtimestamp(epoch)
    return dt.strftime("%Y-%m-%d %H:%M") if date or dt.date() != datetime.now().date() else dt.strftime("%H:%M:%S")


def phase_badge(status: str) -> str:
    s = status.lower()
    if s == "conditional go":
        return ":orange-badge[Conditional GO]"
    if s == "go" or s in ("done", "8a done"):
        return f":green-badge[{status}]"
    if s in ("no-go", "failed"):
        return f":red-badge[{status}]"
    if s in ("running", "in progress"):
        return f":blue-badge[{status}]"
    if s.startswith("frozen"):
        return f":violet-badge[{status}]"
    if s == "partial":
        return ":orange-badge[partial]"
    return f":gray-badge[{status}]"


# ----------------------------------------------------------------------------- probes (cached: they are the slow part)
@st.cache_data(ttl=8, show_spinner=False)
def cached_procs(root: str) -> list[dict[str, Any]] | None:
    return S.python_processes(Path(root)) if PROBES else None


@st.cache_data(ttl=30, show_spinner=False)
def cached_services(root: str) -> list[dict[str, Any]]:
    return S.services(Path(root)) if PROBES else []


@st.cache_data(ttl=8, show_spinner=False)
def cached_git(root: str) -> dict[str, Any]:
    return S.git_info(Path(root))


def get_snapshot() -> dict[str, Any]:
    r = str(REPO)
    return S.snapshot(REPO, procs=cached_procs(r), svc=cached_services(r), git=cached_git(r))


# ----------------------------------------------------------------------------- pieces
def progress_chart(stage: dict[str, Any]) -> alt.Chart | None:
    rows = []
    for i, e in enumerate(stage["unit_events"], 1):
        ts = S.parse_ts(e.get("ts"))
        if ts is not None:
            rows.append({"time": datetime.fromtimestamp(ts), "completed": i, "task": e.get("task"), "fold": e.get("fold"),
                         "config": e.get("config"), "loss": e.get("loss")})
    if len(rows) < 2:
        return None
    df = pd.DataFrame(rows)
    base = alt.Chart(df).encode(
        x=alt.X("time:T", title=None, axis=alt.Axis(format="%H:%M", grid=False)),
        y=alt.Y("completed:Q", title="units completed", axis=alt.Axis(gridColor=GRID, tickMinStep=1),
                scale=alt.Scale(domain=[0, stage["units_total"] or len(rows)])))
    line = base.mark_line(color=BLUE, strokeWidth=2)
    tips = [alt.Tooltip("time:T", format="%H:%M:%S"), "completed:Q", "task:N"]
    if df["fold"].notna().any():
        tips += ["fold:N", "config:N", alt.Tooltip("loss:Q", format=".6f")]
    hover = base.mark_circle(size=120, opacity=0).encode(tooltip=tips)
    layers: list[alt.Chart] = [line, hover]
    if stage.get("eta_epoch") and stage.get("units_total"):
        proj = pd.DataFrame([{"time": rows[-1]["time"], "completed": rows[-1]["completed"]},
                             {"time": datetime.fromtimestamp(stage["eta_epoch"]), "completed": stage["units_total"]}])
        layers.append(alt.Chart(proj).mark_line(color=GREY, strokeWidth=1.5, strokeDash=[4, 4])
                      .encode(x="time:T", y="completed:Q"))
        layers.append(alt.Chart(proj.tail(1)).mark_text(align="right", dx=-4, dy=-8, color=GREY, text="projected finish")
                      .encode(x="time:T", y="completed:Q"))
    return alt.layer(*layers).properties(height=260)


def stage_line(s: dict[str, Any], now: float) -> None:
    c1, c2, c3 = st.columns([2.2, 4, 2.6], vertical_alignment="center")
    c1.markdown(f"{STAGE_BADGE.get(s['status'], s['status'])} &nbsp; **Phase {s['phase']}**")
    with c2:
        st.markdown(s["label"].split(" · ", 1)[-1])
        if s["fraction"] is not None and s["status"] in ("running", "done", "stopped", "failed"):
            st.progress(min(max(s["fraction"], 0.0), 1.0), text=f"{s['units_done']} / {s['units_total']}")
    if s["status"] == "running":
        extra = f"elapsed {dur(s['elapsed_s'])}"
        if s["eta_s"] is not None:
            extra += f" · ≈ {dur(s['eta_s'])} left (finish ≈ {local(s['eta_epoch'])})"
        c3.caption(extra)
    elif s["status"] == "done":
        info = s.get("marker_info") or {}
        bits = [f"finished {ago(s['marker_mtime'], now)}"]
        if info.get("revision"):
            bits.append(f"rev {str(info['revision'])[:7]}{' (dirty)' if info.get('dirty') else ''}")
        if info.get("entries"):
            bits.append(f"{info['entries']} log entries")
        c3.caption(" · ".join(bits))
    elif s["status"] in ("failed", "stopped"):
        c3.caption(f"log last written {ago(s['log_mtime'], now)}")
    else:
        c3.caption(f"`{s['command']}`" if s["command"] else "")


def todo_counts(todo: dict[str, Any]) -> tuple[int, int, int]:
    items = [i for sec in todo["sections"] for i in sec["items"]]
    done = sum(i["state"] == "done" for i in items)
    owner = sum(i["needs_owner"] and i["state"] != "done" for i in items)
    return done, len(items), owner


# ----------------------------------------------------------------------------- views
def view_overview(s: dict[str, Any]) -> None:
    now = s["now"]
    run = s["running"][0] if s["running"] else None
    done, total, owner = todo_counts(s["todo"])
    c = st.columns(5)
    c[0].metric("Running now", run["label"].split(" · ", 1)[-1].split(" (")[0] if run else "Nothing running",
                help=run["command"] if run else "No pipeline stage is running.")
    if run and run["fraction"] is not None:
        c[1].metric("Progress", f"{run['fraction']:.0%}", f"{run['units_done']} of {run['units_total']} units", delta_color="off")
    else:
        c[1].metric("Progress", "—")
    if run and run["eta_epoch"]:
        c[2].metric("Estimated finish", local(run["eta_epoch"]), f"≈ {dur(run['eta_s'])} left (rough)", delta_color="off")
    else:
        c[2].metric("Estimated finish", "—")
    c[3].metric("To-do", f"{done} / {total} done", f"{total - done} open · {owner} need the owner", delta_color="off")
    c[4].metric("Test window", "Locked" if s["unlock"]["locked"] else "Unlocked",
                "one joint unlock after all freezes (D-052)" if s["unlock"]["locked"] else
                f"{len(s['unlock']['entries'])} logged entries", delta_color="off")

    st.subheader("Research pipeline", divider="gray")
    for stg in s["stages"]:
        stage_line(stg, now)

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Current job", divider="gray")
        if run:
            ch = progress_chart(run)
            if ch is not None:
                st.altair_chart(ch, width="stretch")
            st.caption("Each point is one finished unit of work (a model fit on one fold, or one task). The dashed line "
                       "projects the average pace so far; it is a rough estimate.")
        else:
            st.info("No stage is running. The next stage to run is shown as Waiting above, with its command.")
    with right:
        st.subheader("Phases", divider="gray")
        for p in s["phases"]:
            st.markdown(f"**{p['phase']}** · {p['name']} &nbsp; {phase_badge(p['status'])}")
    st.subheader("Recent commits", divider="gray")
    commits = s["git"]["commits"][:6]
    if commits:
        st.dataframe(pd.DataFrame([{"commit": c["sha"], "when": ago(c["time"], now), "message": c["subject"]} for c in commits]),
                     hide_index=True)


def view_jobs(s: dict[str, Any]) -> None:
    now = s["now"]
    for stg in s["stages"]:
        with st.container(border=True):
            stage_line(stg, now)
            if stg["status"] in ("running", "failed", "stopped") and stg["recent_events"]:
                with st.expander("Latest log events", expanded=stg["status"] == "running"):
                    ev = [{k: v for k, v in e.items() if k not in ("level", "logger")} for e in stg["recent_events"][::-1]]
                    st.dataframe(pd.DataFrame(ev), hide_index=True)
            if stg["status"] in ("failed", "stopped") and stg["other_lines"]:
                with st.expander("Log lines that are not events (errors, warnings)", expanded=stg["status"] == "failed"):
                    st.code("\n".join(stg["other_lines"][-25:]), language=None)
    st.subheader("Model selection leaderboard (live)", divider="gray")
    lb = s["results"]["selection_live"]
    if lb:
        st.caption("LightGBM configurations, mean primary loss over the folds finished so far (MAE for continuous tasks, "
                   "Brier for events). Train-year and validation folds only: no test data. A configuration's score is final "
                   "only when all 5 folds are done.")
        df = pd.DataFrame(lb)
        cols = st.columns(min(df["task"].nunique(), 4))
        for col, (task, g) in zip(cols, df.groupby("task", sort=False)):
            with col:
                st.markdown(f"**{task}**")
                g = g.sort_values(["folds_done", "mean_loss_so_far"], ascending=[False, True]).head(12)
                st.dataframe(g[["config", "folds_done", "mean_loss_so_far"]], hide_index=True,
                             column_config={"mean_loss_so_far": st.column_config.NumberColumn("mean loss", format="%.6f"),
                                            "folds_done": st.column_config.NumberColumn("folds")})
    else:
        st.caption("No selection events yet.")
    st.subheader("Project processes", divider="gray")
    procs = s["processes"]
    if procs is None:
        st.caption("Process list unavailable (probe disabled or not on Windows); job status falls back to log activity.")
    elif not procs:
        st.caption("No MarketPulse Python process is running.")
    else:
        st.dataframe(pd.DataFrame([{"pid": p["pid"], "command": p["args"][:140], "memory (MB)": p["memory_mb"],
                                    "started": local(p["started"], date=True)} for p in procs]), hide_index=True)


def view_pipeline(s: dict[str, Any]) -> None:
    st.caption("Status comes from the gate documents and stage markers in the repository, re-read on every refresh.")
    for p in s["phases"]:
        c1, c2, c3 = st.columns([1.2, 3, 4], vertical_alignment="center")
        c1.markdown(f"**Phase {p['phase']}**")
        c2.markdown(f"{p['name']}  \n{phase_badge(p['status'])}")
        c3.caption(p["evidence"])
    st.divider()
    st.markdown("**Rebuild order** · `scripts/phase2/build_canonical.py` → `scripts/phase3/mp3.py build` → "
                "`scripts/phase4/mp4.py run --universe v2` → `scripts/phase5/mp5.py select | fit | freeze` → "
                "`scripts/phase6/mp6.py fit | freeze` → `scripts/phase7/mp7.py freeze` → `scripts/research/unlock_test.py`")


def view_todo(s: dict[str, Any]) -> None:
    t = s["todo"]
    done, total, owner = todo_counts(t)
    st.progress(done / total if total else 0.0, text=f"{done} of {total} items done · {owner} open items need the owner "
                                                      f"· list updated {t['updated'] or '—'}")
    hide = st.toggle("Hide finished items", value=False, key="todo_hide")
    for sec in t["sections"]:
        items = sec["items"]
        d = sum(i["state"] == "done" for i in items)
        with st.expander(f"{sec['section']} · {d}/{len(items)}", expanded=d < len(items)):
            for i in items:
                if hide and i["state"] == "done":
                    continue
                flag = " :orange-badge[Needs owner]" if i["needs_owner"] and i["state"] != "done" else ""
                st.markdown(f"{TODO_ICON[i['state']]} {i['text'].replace('**NEEDS OWNER**', '').strip()}{flag}")
    st.caption(f"Source: `{S.TODO}`")


def _df(rows: list[dict[str, Any]], pct: tuple[str, ...] = ()) -> None:
    if not rows:
        return
    df = pd.DataFrame(rows)
    cfg = {c: st.column_config.NumberColumn(format="percent") for c in pct if c in df}
    st.dataframe(df, hide_index=True, column_config=cfg)


def view_results(s: dict[str, Any]) -> None:
    r = s["results"]
    if s["unlock"]["locked"]:
        st.info("Validation results only. Test-window results stay hidden until the single joint unlock (D-052, D-048).",
                icon="🔒")
    else:
        st.success("The joint test unlock is logged; test results appear below.")
    st.subheader("Phase 4 references (universe v2, validation)", divider="gray")
    _df(r["phase4_references"])
    st.subheader("Phase 5 model selection", divider="gray")
    p5 = r["phase5"]
    if p5["selection"]:
        rows = [{"task": x["task"], "candidate": k, "selected": k == x["selected"], "mean fold loss": v["score"],
                 "VAL fold loss": v["val_loss"]} for x in p5["selection"] for k, v in x["candidates"].items()]
        st.dataframe(pd.DataFrame(rows), hide_index=True,
                     column_config={"mean fold loss": st.column_config.NumberColumn(format="%.6f"),
                                    "VAL fold loss": st.column_config.NumberColumn(format="%.6f")})
    elif r["selection_live"]:
        st.caption("Selection still running: see the live leaderboard in Live jobs.")
    else:
        st.caption("Not run yet.")
    if p5["freeze"]:
        st.markdown(f"**Phase 5 freeze: ML vs the strongest baseline on validation** · frozen {p5['freeze']['frozen_utc']}")
        _df(p5["freeze"]["rows"], ("rel_improvement", "rel_ci95_lo", "rel_ci95_hi"))
        st.caption("rel_improvement > 0 means the ML model's validation loss is lower than the reference's.")
    st.subheader("Phase 6 news value (validation)", divider="gray")
    if r["phase6"]:
        st.caption(f"Frozen {r['phase6']['frozen_utc']}. C = market + news, B = news + calendar, A = market only (Phase 5).")
        _df(r["phase6"]["rows"], ("rel_improvement", "rel_ci95_lo", "rel_ci95_hi"))
    else:
        st.caption("Not frozen yet.")
    st.subheader("Phase 7 calibration and intervals (validation / calibration partitions)", divider="gray")
    if r["phase7"]:
        st.caption(f"Frozen {r['phase7']['frozen_utc']}")
        summ = r["phase7"]["summary"]
        if isinstance(summ, list):
            _df(summ)
        else:
            st.json(summ or {}, expanded=False)
    else:
        st.caption("Not frozen yet.")
    st.subheader("Test results (after the unlock)", divider="gray")
    if r["test"] is None:
        st.caption("Locked.")
    else:
        for ph, rows in r["test"].items():
            st.markdown(f"**Phase {ph}: primary comparisons**")
            _df(rows)


TASK_LABEL = {"RANGE_CONT": "Range size", "GAP_CONT": "Gap size", "RANGE_EVENT": "Range-event probability",
              "GAP_EVENT": "Gap-event probability"}
VERDICT_BADGE = {"improvement": ":green-badge[better]", "worse": ":red-badge[worse]", "inconclusive": ":gray-badge[inconclusive]",
                 "equivalent_within_delta": ":blue-badge[equivalent ±2%]", "no difference detected": ":gray-badge[no difference]",
                 "no regime difference detected": ":gray-badge[no difference]"}


def interval_chart(rows: list[dict[str, Any]], band: float | None = None, xtitle: str = "relative improvement (%)") -> alt.Chart:
    """Point estimate and 95% CI per row (in %), a zero line and an optional ±band (equivalence margin)."""
    df = pd.DataFrame([{"label": r["label"], "est": 100 * r["est"], "lo": 100 * r["lo"] if r["lo"] is not None else None,
                        "hi": 100 * r["hi"] if r["hi"] is not None else None, "verdict": r.get("verdict", "")}
                       for r in rows])
    order = df["label"].tolist()
    y = alt.Y("label:N", sort=order, title=None, axis=alt.Axis(labelLimit=260))
    tips = ["label:N", alt.Tooltip("est:Q", title="estimate %", format="+.2f"), alt.Tooltip("lo:Q", title="95% CI low", format="+.2f"),
            alt.Tooltip("hi:Q", title="95% CI high", format="+.2f"), "verdict:N"]
    layers: list[alt.Chart] = []
    if band:
        b = pd.DataFrame([{"lo": -100 * band, "hi": 100 * band}])
        layers.append(alt.Chart(b).mark_rect(color=GRID, opacity=0.7).encode(x="lo:Q", x2="hi:Q"))
    layers.append(alt.Chart(pd.DataFrame([{"x": 0}])).mark_rule(color=GREY, strokeWidth=1).encode(x="x:Q"))
    layers.append(alt.Chart(df).mark_rule(color=BLUE, strokeWidth=2).encode(
        x=alt.X("lo:Q", title=xtitle, axis=alt.Axis(gridColor=GRID)), x2="hi:Q", y=y, tooltip=tips))
    layers.append(alt.Chart(df).mark_point(color=BLUE, filled=True, size=90, opacity=1).encode(x="est:Q", y=y, tooltip=tips))
    layers.append(alt.Chart(df).mark_text(align="left", dx=8, dy=-10, color=GREY, fontSize=11).encode(
        x="est:Q", y=y, text=alt.Text("est:Q", format="+.2f")))
    return alt.layer(*layers).properties(height=max(110, 46 * len(df)))


def coverage_chart(rows: list[dict[str, Any]], title: str) -> alt.Chart:
    df = pd.DataFrame([{"method": r["method"], "coverage": 100 * r["coverage"]} for r in rows])
    y = alt.Y("method:N", title=None, sort=df["method"].tolist())
    target = alt.Chart(pd.DataFrame([{"x": 90}])).mark_rule(color=GREY, strokeDash=[4, 4]).encode(x="x:Q")
    lab = alt.Chart(pd.DataFrame([{"x": 90, "t": "target 90%"}])).mark_text(align="left", dx=4, dy=-4, color=GREY, baseline="bottom") \
        .encode(x="x:Q", y=alt.value(0), text="t:N")
    dots = alt.Chart(df).mark_point(color=BLUE, filled=True, size=90, opacity=1).encode(
        x=alt.X("coverage:Q", title="share of days at or below the bound (%)", scale=alt.Scale(domain=[85, 95]),
                axis=alt.Axis(gridColor=GRID)),
        y=y, tooltip=["method:N", alt.Tooltip("coverage:Q", format=".1f")])
    text = alt.Chart(df).mark_text(align="left", dx=8, color=GREY, fontSize=11).encode(
        x="coverage:Q", y=y, text=alt.Text("coverage:Q", format=".1f"))
    return alt.layer(target, lab, dots, text).properties(title=title, height=170)


def _pct(v: Any, signed: bool = True) -> str:
    return "—" if v is None else (f"{100 * v:+.2f}%" if signed else f"{100 * v:.1f}%")


def _ci(lo: Any, hi: Any) -> str:
    return "—" if lo is None or hi is None else f"[{100 * lo:+.2f}, {100 * hi:+.2f}]"


def _p(v: Any) -> str:
    return "—" if v is None else (f"{v:.2g}" if v < 0.001 else f"{v:.3f}")


def view_test_results(s: dict[str, Any]) -> None:
    rep = s["results"].get("test_report")
    st.header("Test results: 2022-01-03 to 2023-12-28", divider="gray")
    if rep is None:
        st.info("The test window is locked. Results appear here only after the single joint unlock (D-052).", icon="🔒")
        return
    u = rep["unlock"]
    st.caption(f"Opened once, jointly for Phases 5–7, at {u.get('utc', '—')} (revision `{str(u.get('revision', ''))[:7]}`). "
               "99,881 forecasts on 500 trading days, 242 large US companies. Historical research only: not a forecast "
               "and not advice. Full write-up: `docs/FINAL_REPORT.md`.")

    st.subheader("1 · Does machine learning beat the simple baselines?", divider="gray")
    st.markdown("**Mostly yes, by a few percent.** The LightGBM model beats the best simple rule (chosen on 2019–2020 data) "
                "for gap size, range size and gap-event probability. For range-event probability the result is inconclusive.")
    p5 = rep["p5_primary"]
    if p5:
        st.altair_chart(interval_chart([{"label": f"{TASK_LABEL.get(r['task'], r['task'])} vs {r['reference']}",
                                         "est": r["rel_improvement"], "lo": r["rel_ci95_lo"], "hi": r["rel_ci95_hi"],
                                         "verdict": r["verdict"]} for r in p5]), use_container_width=True)
        st.caption("Dot = estimated improvement in forecast error (right of 0 = ML better); line = 95% confidence interval.")
        st.dataframe(pd.DataFrame([{"task": TASK_LABEL.get(r["task"], r["task"]), "ML model": r["model"],
                                    "baseline": r["reference"], "improvement": _pct(r["rel_improvement"]),
                                    "95% CI": _ci(r["rel_ci95_lo"], r["rel_ci95_hi"]), "Holm p": _p(r["p_holm"]),
                                    "verdict": r["verdict"]} for r in p5]), hide_index=True)
    c4 = next((r for r in rep["p5_secondary"] if r.get("reference") == "C4_har_inspired"), None)
    if c4:
        st.warning(f"Caveat: on range size the ML model is **{_pct(c4['rel_improvement'])}** against the HAR-inspired baseline "
                   f"C4 (95% CI {_ci(c4['rel_ci95_lo'], c4['rel_ci95_hi'])}). C4 was not the pre-registered target, "
                   "because C3 had the lower validation error, but on test it is the strongest simple rule.", icon="⚠️")
    if rep["p5_q90"]:
        st.markdown("**Worst-likely-move bound (90th percentile), ML vs trailing-year empirical bound:**")
        st.dataframe(pd.DataFrame([{"task": TASK_LABEL.get(r["task"], r["task"]), "improvement (pinball loss)":
                                    _pct(r["rel_improvement"]), "95% CI": _ci(r["rel_ci95_lo"], r["rel_ci95_hi"]),
                                    "coverage ML": _pct(r["coverage_model"], False),
                                    "coverage baseline": _pct(r["coverage_reference"], False)} for r in rep["p5_q90"]]),
                     hide_index=True)
        st.caption("Post-unlock correction D-057: the original evaluator compared the baseline with itself; this is the "
                   "recomputed, pre-registered comparison on the frozen predictions.")

    st.subheader("2 · Does news add predictive value?", divider="gray")
    st.markdown("**No.** Adding news-activity features (date-only FNSPID headlines, usable one day late) to the market model "
                "changes the error by less than 0.3% on every task. Three tasks are statistically equivalent within ±2% "
                "(shaded band); range size is very slightly worse.")
    p6 = rep["p6_primary"]
    if p6:
        st.altair_chart(interval_chart([{"label": f"{r['p_id']} · {TASK_LABEL.get(r['task'], r['task'])}",
                                         "est": r["rel_improvement"], "lo": r["rel_ci95_lo"], "hi": r["rel_ci95_hi"],
                                         "verdict": r["verdict"]} for r in p6], band=0.02,
                                       xtitle="improvement from adding news (%)"), use_container_width=True)
        st.caption("Shaded band = ±2% equivalence margin (D-017). Right of 0 = news helps.")
        st.dataframe(pd.DataFrame([{"test": r["p_id"], "task": TASK_LABEL.get(r["task"], r["task"]),
                                    "market + news vs market only": _pct(r["rel_improvement"]),
                                    "95% CI": _ci(r["rel_ci95_lo"], r["rel_ci95_hi"]), "Holm p": _p(r["p_holm"]),
                                    "equivalence p (±2%)": _p(r["tost_p_tost"]), "verdict": r["verdict"]} for r in p6]),
                     hide_index=True)
    b = [r for r in rep["p6_secondary"] if r.get("comparison") == "B_vs_A"]
    if b:
        st.markdown("**News on its own (no price history) is far worse than market data:** " + " · ".join(
            f"{TASK_LABEL.get(r['task'], r['task'])} {_pct(r['rel_improvement'])}" for r in b))
    if rep["p6_h3"]:
        h = rep["p6_h3"]
        st.caption(f"H3 (range vs gap, descriptive): range effect {_pct(h.get('rel_effect_range'))} − gap effect "
                   f"{_pct(h.get('rel_effect_gap'))} = {_pct(h.get('difference'))}, 95% CI "
                   f"{_ci(h.get('boot_ci95_lo'), h.get('boot_ci95_hi'))}. Only date-only lagged news could be tested; "
                   "verified-time news is NO-GO and sentiment was infeasible.")

    st.subheader("3 · Are the probabilities and risk bounds reliable?", divider="gray")
    st.markdown("**Neither pre-registered hypothesis holds up after correcting for multiple tests.** Updating online is no "
                "better than a fixed calibration (H5), and calibration does not clearly differ in volatile periods (H4).")
    p7 = rep["p7_primary"]
    if p7:
        def est7(r: dict[str, Any]) -> str:
            if r.get("estimate") is not None:
                return f"{r['estimate']:+.3f}"
            return f"{r['diff']:+.4f}" if r.get("diff") is not None else "—"
        st.dataframe(pd.DataFrame([{"test": r["id"], "comparison": r.get("comparison") or r.get("statistic"),
                                    "estimate": est7(r),
                                    "95% CI": "—" if r.get("boot_ci95_lo") is None else
                                    f"[{r['boot_ci95_lo']:+.4f}, {r['boot_ci95_hi']:+.4f}]",
                                    "raw p": _p(r.get("p_family") if r.get("p_family") is not None else r.get("p_boot")),
                                    "Holm p": _p(r.get("p_holm")), "verdict": r["verdict"]} for r in p7]), hide_index=True)
        st.caption("H5: positive = online better. H4: high-volatility regime minus mid regime (no low-volatility session "
                   "occurred in 2022–2023).")
    cal = rep["p7_calibration"]
    if cal:
        c1, c2 = st.columns(2)
        for col, task, note in ((c1, "RANGE_EVENT", "Calibration helps: error (ECE) drops from 0.042 to about 0.01."),
                                (c2, "GAP_EVENT", "Already well calibrated; static Platt makes it slightly worse.")):
            with col:
                st.markdown(f"**{TASK_LABEL[task]}** · {note}")
                st.dataframe(pd.DataFrame([{"method": r["method"], "Brier": f"{r['brier']:.5f}",
                                            "calibration error (ECE)": f"{r['ece_10']:.4f}", "slope": f"{r['slope']:.3f}"}
                                           for r in cal if r["task"] == task]), hide_index=True)
    iv = rep["p7_intervals"]
    if iv:
        st.markdown("**90% risk bound coverage** (how often the actual move stayed at or below the bound). Adaptive "
                    "conformal (ACI) lands closest to the 90% target for both range and gap.")
        c1, c2 = st.columns(2)
        for col, task in ((c1, "RANGE_CONT"), (c2, "GAP_CONT")):
            col.altair_chart(coverage_chart([r for r in iv if r["task"] == task], TASK_LABEL[task]), use_container_width=True)
        yr = rep["p7_intervals_year"]
        if yr:
            tab = {}
            for r in yr:
                tab.setdefault((TASK_LABEL.get(r["task"], r["task"]), r["method"]), {})[r["value"]] = _pct(r["coverage"], False)
            st.dataframe(pd.DataFrame([{"task": t, "method": m, **v} for (t, m), v in tab.items()]), hide_index=True)
            st.caption("By year: the trailing-year baseline (Q0) swings from under- to over-covering; ACI stays near 90%.")
    if rep["p7_caveat"]:
        st.caption(f"Caveat: {rep['p7_caveat']}")


def view_decisions(s: dict[str, Any]) -> None:
    dec = s["decisions"]
    df = pd.DataFrame(dec)
    if df.empty:
        st.caption("No decision log found.")
        return
    counts = df["category"].value_counts()
    cols = st.columns(min(len(counts), 6))
    for col, (cat, n) in zip(cols, counts.items()):
        col.metric(str(cat), int(n))
    cats = st.multiselect("Show categories", list(counts.index), default=list(counts.index), key="dec_cats")
    q = st.text_input("Search", key="dec_q", placeholder="e.g. D-046 or universe")
    view = df[df["category"].isin(cats)]
    if q:
        m = view["id"].str.contains(q, case=False) | view["title"].str.contains(q, case=False) | \
            view["status"].fillna("").str.contains(q, case=False)
        view = view[m]
    st.dataframe(view[["id", "title", "category", "status"]], hide_index=True,
                 column_config={"status": st.column_config.TextColumn(width="large")})
    st.caption(f"{len(dec)} decisions · source `{S.DECISION_LOG}` · only ACCEPTED entries are binding.")


def view_git(s: dict[str, Any]) -> None:
    now = s["now"]
    g = s["git"]
    c = st.columns(3)
    c[0].metric("Branch", g["branch"] or "—")
    c[1].metric("Uncommitted files", len(g["dirty_files"]))
    t = s["tests"]
    if t:
        bad = t["failures"] + t["errors"]
        c[2].metric("Last test run", f"{t['tests'] - bad - t['skipped']} passed", f"{bad} failed · {t['skipped']} skipped · "
                    f"{ago(t['mtime'], now)}", delta_color="inverse" if bad else "off")
    else:
        c[2].metric("Last test run", "not recorded", "run pytest with --junitxml=logs/pytest_last.xml", delta_color="off")
    if g["dirty_files"]:
        with st.expander("Uncommitted files"):
            st.code("\n".join(g["dirty_files"]), language=None)
    st.subheader("Commits", divider="gray")
    st.dataframe(pd.DataFrame([{"commit": x["sha"], "time": local(x["time"], date=True), "message": x["subject"]}
                               for x in g["commits"]]), hide_index=True)
    st.subheader("Local services (127.0.0.1)", divider="gray")
    if not s["services"]:
        st.caption("Service probe disabled.")
    for sv in s["services"]:
        st.markdown(f"{':green-badge[up]' if sv['up'] else ':gray-badge[not running]'} &nbsp; {sv['name']} · `{sv['url']}`")
    st.caption("Start the forecast dashboard with `.venv/Scripts/python scripts/phase8/run_dashboard.py`.")
    st.subheader("Environment", divider="gray")
    pk = []
    for name in ("polars", "pyarrow", "numpy", "lightgbm", "scipy", "exchange_calendars", "streamlit", "fastapi"):
        try:
            pk.append({"package": name, "version": metadata.version(name)})
        except metadata.PackageNotFoundError:
            pk.append({"package": name, "version": "not installed"})
    st.dataframe(pd.DataFrame(pk), hide_index=True)
    st.caption(f"Python {sys.version.split()[0]} · blocked by Windows Application Control and not used: DuckDB, torch "
               "(decision log D-050).")


RENDER = dict(zip(VIEWS, (view_overview, view_jobs, view_pipeline, view_todo, view_results, view_test_results, view_decisions,
                          view_git)))


# ----------------------------------------------------------------------------- page
st.set_page_config(page_title="MarketPulse · Live monitor", layout="wide", page_icon="📈")
with st.sidebar:
    st.markdown("### MarketPulse monitor")
    view = st.radio("View", VIEWS, key="view", label_visibility="collapsed")
    every = st.select_slider("Refresh every", options=[5, 10, 30, 60], value=10, format_func=lambda v: f"{v} s", key="every")
    paused = st.toggle("Pause live refresh", value=False, key="paused")
    st.caption("Read-only. Reads logs, reports, docs and git in this repository; writes nothing; listens on 127.0.0.1 only.")
    st.caption(f"Repository: `{REPO}`")


@st.fragment(run_every=None if paused else every)
def live() -> None:
    t0 = time.time()
    snap = get_snapshot()
    st.title("MarketPulse · live project monitor")
    failed = [x["label"] for x in snap["stages"] if x["status"] == "failed"]
    if failed:
        st.error("Failed: " + "; ".join(failed) + ". Open Live jobs for the log.")
    st.caption(f"Refreshed {local(snap['now'])} ({'paused' if paused else f'every {every} s'}) in {time.time() - t0:.1f} s · "
               "research platform for range and gap risk; nothing here is a forecast or advice.")
    RENDER[view](snap)


live()
