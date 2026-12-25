# MarketPulse

A research platform that forecasts next-session **intraday range risk** and **overnight gap risk** for US equities, and tests whether financial news adds predictive value. It is not a direction predictor and gives no trading advice.

## Sources of truth (in order)

1. [PRD.md](PRD.md) v2.0. Its §4 formulas are corrupted; use the restatement in [docs/planning/01_PRD_AUDIT.md §10](docs/planning/01_PRD_AUDIT.md).
2. [docs/decisions/DECISION_LOG.md](docs/decisions/DECISION_LOG.md). Only ACCEPTED entries are binding.
3. [docs/planning/](docs/planning/README.md): architecture, data plan, research plan, checklist.
4. [CONTEXT.md](CONTEXT.md) and `configs/forecast.yaml` / `configs/universe.yaml` describe the Phase 0 pilot. Those two configs are hash-frozen: **never edit them**.

## Current state (2026-12-25)

- Phase 1 gate: **CONDITIONAL GO**, historical research only (`reports/DATA_SOURCE_DECISION_LOG.md`).
- Phase 2 gate: **CONDITIONAL GO** (`docs/PHASE_2_GATE_DECISION.md`). Canonical FNSPID tables under `data/curated/` (gitignored); universe `mp-universe-liquid200-v1`, 388 issues, 2010–2023.
- Phase 3 gate: **CONDITIONAL GO** for market-only and FNSPID date-lagged views; NO-GO for verified-time news (`docs/PHASE_3_GATE_DECISION.md`). Real build in `data/processed/phase3/`.
- Phase 4: real baselines run on v1 and v2 (`docs/PHASE_4_GATE_DECISION.md`, `docs/PHASE_4_V2_GATE_NOTE.md`). Universe v2 (413 issues, D-014v2) is primary from Phase 5.
- Phases 5–7 done: **the joint test unlock (D-052) was used once on 2026-12-25** (`reports/phase5/test_access_log.jsonl`). Gate docs `docs/PHASE_{5,6,7}_GATE_DECISION.md`; final report `docs/FINAL_REPORT.md`. Never re-run an evaluation to get a different result; any post-unlock change is a labelled `*_v2` experiment or a documented correction (D-057).
- Phase 8a dashboard (2026-12-17): `scripts/phase8/build_serving_store.py` → `run_dashboard.py`. FastAPI `src/marketpulse/api/` + Streamlit `app/`, 127.0.0.1 only. Nothing after 2021-12-30 is served (D-048); never weaken the builder filter, the query clamps or the 409s.
- Live project monitor (2026-12-20, D-054): `scripts/monitor/run_monitor.py` → http://127.0.0.1:8502. It reads logs, markers, docs and git (`src/marketpulse/monitor/`). Long stages should log JSON events to `logs/<stage>.err` so it can track them.
- The pending decisions (D-000, D-014, D-015, D-017, D-034, D-040, D-041, D-043) were made **by delegation** on 2026-12-16 and are marked as such in the decision log.
- Rebuild order: `scripts/phase2/build_canonical.py` → `scripts/phase3/mp3.py build` → `scripts/phase4/mp4.py precheck` → `mp4.py run` (add the v2 configs / `--universe v2`) → `mp5.py precheck`/`select` → `scripts/research/run_to_freeze.py`. Commands: `docs/FINAL_REPORT.md` §9.
- Environment: use `.venv` (Polars, pyarrow, exchange_calendars, PyYAML, pytest). DuckDB is blocked by Windows Application Control.
- Tests: `.venv/Scripts/python -m pytest`. CLIs: `scripts/phase3/mp3.py`, `scripts/phase4/mp4.py`.
- `docs/phase-0/*` is missing, so `scripts/check_phase0.py` and `scripts/validate_skills.py` fail (D-002).

## Hard rules

- Do not build a component whose **Blocked by** decisions in [the checklist](docs/planning/07_IMPLEMENTATION_CHECKLIST.md) are not ACCEPTED. Never turn an UNRESOLVED decision into a code default.
- No look-ahead. An input is usable for origin *t* only if `available_at_utc ≤ cutoff_utc(t)`.
- Range and gap stay separate in every dataset, model, metric and UI element.
- Never overwrite raw source fields. Every row exclusion is counted with a reason code.
- Chronological splits only. Never compute target statistics inside the locked test window.
- Never invent provider capabilities, data coverage or metric values. Every number cites a run manifest or a source with its access date.
- No secrets in files. Use `MARKETPULSE_*` environment variables.
- Do not add a dependency without a decision-log entry stating its purpose.
- Tag claims: REQ, VERIFIED, ACCEPTED, PROPOSED, PROVISIONAL, UNRESOLVED.

## Skills

Use these when the task matches:

- `financial-data-engineering`: ingestion, FNSPID, validation, timestamps, calendars, corporate actions, storage.
- `point-in-time-ml`: features, targets, thresholds, splits, leakage tests, fitting transforms.
- `financial-forecasting-research`: baselines, metrics, hypothesis tests, calibration, intervals, shift analysis, reporting.

The `.agents/skills/` pack (ponytail, science-review, …) is the earlier Codex pack. Consult it for review checklists, but these three skills take precedence in Claude Code.

## Conventions

Python 3.11, `src/marketpulse`, type hints with `mypy --strict`, `ruff`, `pytest`. Layout and conventions are in [03_REPOSITORY_STRUCTURE.md](docs/planning/03_REPOSITORY_STRUCTURE.md). Store UTC; the market clock is `America/New_York`; sessions come from the XNYS calendar.
