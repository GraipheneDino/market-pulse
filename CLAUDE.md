# MarketPulse

A research platform that forecasts next-session **intraday range risk** and **overnight gap risk** for US equities, and tests whether financial news adds predictive value. It is not a direction predictor and gives no trading advice.

## Sources of truth (in order)

1. [PRD.md](PRD.md) v2.0. Its §4 formulas are corrupted; use the restatement in [docs/planning/01_PRD_AUDIT.md §10](docs/planning/01_PRD_AUDIT.md).
2. [docs/decisions/DECISION_LOG.md](docs/decisions/DECISION_LOG.md). Only ACCEPTED entries are binding.
3. [docs/planning/](docs/planning/README.md): architecture, data plan, research plan, checklist.
4. [CONTEXT.md](CONTEXT.md) and `configs/forecast.yaml` / `configs/universe.yaml` describe the Phase 0 pilot. Those two configs are hash-frozen: **never edit them**.

## Current state (2026-12-16)

- Phase 1 gate: **CONDITIONAL GO**, historical research only (`reports/DATA_SOURCE_DECISION_LOG.md`).
- Phase 2: **not started**.
- Phase 3: code and tests only. Gate **NO-GO** until Phase 2 exists (`docs/PHASE_3_GATE_DECISION.md`).
- Phase 4: baseline code and tests only. Gate **NO-GO**; `scripts/phase4/mp4.py precheck` exits 3 (`docs/PHASE_4_GATE_DECISION.md`). Synthetic fixture outputs are never performance evidence.
- Environment: use `.venv` (Polars, pyarrow, exchange_calendars, PyYAML, pytest). DuckDB is blocked by Windows Application Control.
- Tests: `.venv/Scripts/python -m pytest` (163 pass). CLIs: `scripts/phase3/mp3.py`, `scripts/phase4/mp4.py`.
- Git: on `main` with remote `origin`. Phase 4 work is uncommitted (owner's choice).
- `docs/phase-0/*` is missing, so `scripts/check_phase0.py` and `scripts/validate_skills.py` fail (D-002).
- D-000 (PRD vs Phase 0 pilot precedence) is UNRESOLVED and blocks Phase 2.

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
