# MarketPulse

A research platform that forecasts **next-session intraday range risk** and **overnight gap risk** for US equities, and tests whether financial news adds predictive value beyond market data alone.

MarketPulse is a risk-forecasting and research project. It does not predict stock direction, issue trading signals or give investment advice.

## Status (2026-12-17)

| Phase | State |
|---|---|
| 0 Specification | Pilot adopted; its supporting `docs/phase-0/` files are **missing** (D-002) |
| 1 Data feasibility | **CONDITIONAL GO**, historical research only. See [DATA_SOURCE_DECISION_LOG.md](reports/DATA_SOURCE_DECISION_LOG.md) |
| 2 Data engineering | **CONDITIONAL GO**: canonical FNSPID tables, 388-issue liquid-equity universe 2010–2023. See [PHASE_2_GATE_DECISION.md](docs/PHASE_2_GATE_DECISION.md) |
| 3 Dataset construction | **CONDITIONAL GO**: 697,107 real samples; market-only and date-lagged news views. See [PHASE_3_GATE_DECISION.md](docs/PHASE_3_GATE_DECISION.md) |
| 4 Statistical baselines | Run on real data (C0–C4, E0–E1). See [PHASE_4_GATE_DECISION.md](docs/PHASE_4_GATE_DECISION.md) |
| 5–7 ML models, news value, calibration | Not started ([Phase 5 specification](docs/PHASE_5_SPECIFICATION.md) drafted) |
| 8a Dashboard (early) | Historical-replay dashboard on the Phase 4 baselines, data visible through 2021-12-30. See [PHASE_8A_DASHBOARD.md](docs/PHASE_8A_DASHBOARD.md) |

Phase 4 baseline results on real data exist (`reports/phase4/`). No ML model (Phase 5) has been trained, and the news-value question (Phase 6) is untested.

## What it forecasts

For issue *i* and origin session *t* (cutoff 20:00 `America/New_York`, **provisional**):

| Target | Definition |
|---|---|
| Range | `ln(H / L)` of the next regular session |
| Gap | `abs(ln(O_next / C_t))` |
| Range / gap event | Target exceeds the 227th smallest of the previous 252 valid observations (strict `>`) |

Prices are split-adjusted, not dividend-adjusted. Range and gap are modelled separately throughout. The research question is in [PRD.md](PRD.md); corrected formulas are in [docs/planning/01_PRD_AUDIT.md](docs/planning/01_PRD_AUDIT.md) §10.

## Setup

Requires Python 3.11 on Windows (tested) or similar.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install polars pyarrow pandas exchange_calendars pyyaml pytest
.venv\Scripts\python -m pytest          # 274 tests
```

DuckDB is **not** used: Windows Application Control blocked its DLL on the development machine, so Polars and Parquet are used instead (see the D-019 amendment).

Credentials are read only from environment variables, for example `MARKETPULSE_MASSIVE_API_KEY`. Never put keys in files.

## Usage

### Phase 1 audit scripts (`scripts/phase1/`)

| Script | Purpose |
|---|---|
| `download_fnspid.py` | Download FNSPID from a pinned Hugging Face revision; verify SHA-256 |
| `audit_fnspid_prices.py`, `stage_fnspid_news.py`, `audit_fnspid_news.py` | Stage and audit FNSPID prices and news; write CSV/JSON to `reports/phase1/` |
| `reconcile_prices.py` | Compare FNSPID against an independent source |
| `provider_reachability.py` | Credential-free network probe of data providers |
| `massive_smoke_test.py`, `news_latency_poller.py` | Need a Massive key; without one they report BLOCKED |
| `check_determinism.py` | Rebuild and compare hashes |

FNSPID is about 29.6 GB. It is downloaded to `data/raw/` (gitignored, read-only).

### Phase 3 CLI (`scripts/phase3/mp3.py`)

```powershell
.venv\Scripts\python scripts/phase3/mp3.py inspect-sources            # lists missing Phase 2 inputs, exit 3
.venv\Scripts\python scripts/phase3/mp3.py build --fixture            # synthetic fixture build (test evidence only)
.venv\Scripts\python scripts/phase3/mp3.py quality-check --build data/processed/fixture_build
.venv\Scripts\python scripts/phase3/mp3.py rebuild --manifest data/processed/fixture_build/lineage.json
.venv\Scripts\python scripts/phase3/mp3.py leakage-test
```

Exit codes: 0 ok, 2 contract or config error, 3 BLOCKED, 4 check failed. All commands accept `--dry-run`. A real build (`build` without `--fixture`) requires Phase 2 outputs and currently exits 3.

### Phase 4 CLI (`scripts/phase4/mp4.py`)

```powershell
.venv\Scripts\python scripts/phase4/mp4.py precheck     # every Phase 4 entry gate; exit 3 while blocked
.venv\Scripts\python scripts/phase4/mp4.py run          # real-data baselines; refuses (exit 3) until gates pass
.venv\Scripts\python scripts/phase4/mp4.py run --fixture   # synthetic fixture only; outputs stamped NOT performance evidence
```

### Dashboard (Phase 8a, historical replay)

```powershell
.venv\Scripts\python -m pip install "streamlit>=1.40" "fastapi>=0.110" "uvicorn>=0.30" "httpx>=0.27"   # D-047
.venv\Scripts\python scripts/phase8/build_serving_store.py    # ~20 s; writes data/serving/<store_id>/
.venv\Scripts\python scripts/phase8/run_dashboard.py          # API 127.0.0.1:8765, UI http://127.0.0.1:8501
```

Read-only FastAPI under `/api/v1` and a Streamlit UI that talks only to the API. Everything after 2021-12-30 is withheld until the Phase 5 test unlock (D-048). Owner-only, local use: the licences do not permit a public dashboard. Details: [PHASE_8A_DASHBOARD.md](docs/PHASE_8A_DASHBOARD.md).

### Live project monitor

```powershell
.venv\Scripts\python scripts/monitor/run_monitor.py          # http://127.0.0.1:8502, refreshes every 10 s
```

A read-only view of the project as it runs (D-054):

- running jobs, with progress and a rough finish estimate;
- the research pipeline and phase gates;
- the to-do list;
- validation results so far;
- decisions, git, tests and local services.

It reads repository files only. Test results appear after the joint unlock (D-052).

## Repository layout

```text
src/marketpulse/
  core/       calendar (XNYS, cutoffs), config loading, JSON logging
  audit/      timestamp classes, OHLC checks, corporate actions, dedup (Phase 1)
  datasets/   input contract, samples, views, splits, pipeline, synthetic fixtures
  labels/     range/gap targets, event thresholds
  features/   market features
  news/       availability classes, news features
  providers/  Massive client, first-observed latency capture
  lineage/    deterministic manifests
  baselines/  Phase 4 baselines, metrics, gates
  serving/    Phase 8a serving store builder and read-only queries
  api/        Phase 8a FastAPI app
app/          Phase 8a Streamlit UI (Home.py, pages/, dashlib/)
configs/      versioned YAML (targets, features, news_availability, splits, dataset_build)
scripts/      phase1/ audit scripts, phase2–4 CLIs, phase8/ dashboard build and launcher
tests/        unit/, integration/, leakage/
reports/      Phase 1 audit reports; reports/phase1/ holds machine-readable outputs
docs/         planning/, decisions/, Phase 3 dictionary, dataset card, leakage audit, gate decision
data/         gitignored: raw/, staged/, processed/
.claude/skills/  project skills for Claude Code; .agents/skills/ earlier Codex skill pack
```

## Key findings so far

- FNSPID news is 98.6% date-only for ticker-tagged records, so it supports only a separately labelled, at-least-one-session-lagged research family, never strict same-session point-in-time use.
- The FNSPID price files splice two download vintages; the gap target is voided at the joins (D-033).
- Massive's terms restrict ML training and public display (D-035). No source currently permits a public dashboard.
- The 20:00 ET cutoff is unvalidated; live news latency has not been measured.

Details: [FNSPID_AUDIT_REPORT.md](reports/FNSPID_AUDIT_REPORT.md), [FNSPID_PRICE_AUDIT.md](reports/FNSPID_PRICE_AUDIT.md), [NEWS_TIMESTAMP_AUDIT.md](reports/NEWS_TIMESTAMP_AUDIT.md), [LICENSING_REVIEW_REGISTER.md](reports/LICENSING_REVIEW_REGISTER.md).

## Documentation map

| Document | Contents |
|---|---|
| [docs/MARKETPULSE_HANDBOOK.md](docs/MARKETPULSE_HANDBOOK.md) | **Start here:** the whole project explained, with reference and runbooks |
| [PRD.md](PRD.md) | Product requirements v2.0 |
| [docs/planning/README.md](docs/planning/README.md) | Audit, architecture, data and research plans, risks, checklist |
| [docs/decisions/DECISION_LOG.md](docs/decisions/DECISION_LOG.md) | Every decision and its status (only ACCEPTED entries bind) |
| [docs/PHASE_3_DATA_DICTIONARY.md](docs/PHASE_3_DATA_DICTIONARY.md) | Labels, features, reason codes |
| [docs/PHASE_3_DATASET_CARD.md](docs/PHASE_3_DATASET_CARD.md) | Dataset design and limitations |
| [docs/PHASE_3_LEAKAGE_AUDIT.md](docs/PHASE_3_LEAKAGE_AUDIT.md) | Leakage controls and test evidence |
| [docs/AGENT_SKILLS_README.md](docs/AGENT_SKILLS_README.md) | The earlier Codex skill pack |
| [docs/PHASE_8A_DASHBOARD.md](docs/PHASE_8A_DASHBOARD.md) | Dashboard: running it, pages, API, visibility policy, limits |
| [CLAUDE.md](CLAUDE.md) | Project instructions for Claude Code |

## Licensing and data use

FNSPID is treated as CC BY-NC 4.0 (non-commercial; its sources conflict, D-025). Do not redistribute article text. Provider terms are summarised in [LICENSING_REVIEW_REGISTER.md](reports/LICENSING_REVIEW_REGISTER.md); that register records published terms and is not legal advice.

## Next steps

1. Owner decisions: D-014v2 (deny-list universe), D-046 (precision rule), and the [Phase 5 specification](docs/PHASE_5_SPECIFICATION.md).
2. Commit, then rerun `mp4.py run` on the clean revision (the published Phase 4 run recorded a dirty tree).
3. If D-014v2 is accepted, rebuild Phases 2–4 and the serving store on the v2 universe.
4. Phase 5: pre-register, then run market-only ML against the strongest baselines.
