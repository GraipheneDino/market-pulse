# MarketPulse handbook

**What this is.** A single, complete guide to MarketPulse: what the project is, every technical component, how each one works, and how to operate it. It describes the repository as it stands on **2026-12-17** (HEAD `616e735` plus the dashboard work).

**Who it is for.** Anyone who needs to understand or run the project without reading every planning document first. It assumes basic Python and some familiarity with daily stock prices. It explains everything else.

**How it relates to other documents.** This handbook summarises and links; it does not override. If it disagrees with a binding source, the binding source wins (see §3.1). Numbers quoted here come from run manifests or gate documents, named next to each number.

**Note on `MarketPulse_Project_Guide.md`** (repository root). That file is the original **design proposal** written before any code existed. Its phase numbering and many of its "suggested" choices (for example a news-integration Phase 4) differ from what was built. Read it for background only.

---

## Contents

**Part I: What MarketPulse is**
1. [The project in one page](#1-the-project-in-one-page)
2. [Core concepts and vocabulary](#2-core-concepts-and-vocabulary)
3. [Governance: decisions, gates and rules](#3-governance-decisions-gates-and-rules)

**Part II: How it works**
4. [System overview](#4-system-overview)
5. [The time model](#5-the-time-model)
6. [Phase 1: data sources and feasibility audit](#6-phase-1-data-sources-and-feasibility-audit)
7. [Phase 2: canonical tables and the research universe](#7-phase-2-canonical-tables-and-the-research-universe)
8. [Phase 3: the forecasting dataset](#8-phase-3-the-forecasting-dataset)
9. [Phase 4: statistical baselines](#9-phase-4-statistical-baselines)
10. [Phases 5–7: ML, news value and reliability (done)](#10-phases-57-ml-news-value-and-reliability-done)
11. [Phase 8a: the dashboard and API](#11-phase-8a-the-dashboard-and-api)
12. [Leakage prevention, lineage and reproducibility](#12-leakage-prevention-lineage-and-reproducibility)
13. [A single forecast traced end to end](#13-a-single-forecast-traced-end-to-end)

**Part III: Reference**
14. [Repository layout](#14-repository-layout)
15. [Python package reference](#15-python-package-reference)
16. [Configuration reference](#16-configuration-reference)
17. [Command-line reference](#17-command-line-reference)
18. [Test suite reference](#18-test-suite-reference)

**Part IV: Operating it**
19. [Setup](#19-setup)
20. [Runbooks](#20-runbooks)
21. [Troubleshooting](#21-troubleshooting)
22. [Rules for changing things](#22-rules-for-changing-things)

**Part V: Status**
23. [Results so far](#23-results-so-far)
24. [Limitations](#24-limitations)
25. [Open decisions and next steps](#25-open-decisions-and-next-steps)
26. [Known stale statements in other documents](#26-known-stale-statements-in-other-documents)

---

# Part I: What MarketPulse is

## 1. The project in one page

### 1.1 Purpose

MarketPulse is a research platform for US equities. For each stock and each trading day, it forecasts how **turbulent the next trading session** is likely to be. It also asks a research question: **does financial news improve those forecasts beyond what price and volume data already provide?**

It forecasts four things per stock per day, always kept separate:

| Task id | Question | Unit |
|---|---|---|
| `RANGE_CONT` | How wide will tomorrow's high-to-low range be? | log ratio, displayed as % |
| `GAP_CONT` | How large will tomorrow's opening gap be (open vs today's close), in either direction? | absolute log ratio, displayed as % |
| `RANGE_EVENT` | What is the probability that tomorrow's range is unusually large *for this stock*? | probability |
| `GAP_EVENT` | What is the probability that tomorrow's gap is unusually large *for this stock*? | probability |

### 1.2 What it is not

- **Not a direction predictor.** It never says whether a price will go up or down.
- **Not a trading system.** It produces no signals, orders or positions.
- **Not investment advice.** Every user-facing surface carries this caveat.
- **Not live.** No current-data source is approved (decision D-022 is UNRESOLVED), so everything runs on historical data in "replay" mode.

### 1.3 Where the project stands (2026-12-17)

| Phase | What it does | State | Evidence |
|---|---|---|---|
| 0 Specification | Freeze the product and prediction contract | Pilot adopted; supporting `docs/phase-0/` files missing (D-002) | `CONTEXT.md`, `configs/forecast.yaml` |
| 1 Data feasibility | Audit candidate data sources and licences | **CONDITIONAL GO**, historical research only | [DATA_SOURCE_DECISION_LOG.md](../reports/DATA_SOURCE_DECISION_LOG.md) |
| 2 Data engineering | Build clean canonical tables and the stock universe | **CONDITIONAL GO** | [PHASE_2_GATE_DECISION.md](PHASE_2_GATE_DECISION.md) |
| 3 Dataset construction | Build labelled, leakage-safe forecasting samples | **CONDITIONAL GO** (market-only and date-lagged news); NO-GO for verified-time news | [PHASE_3_GATE_DECISION.md](PHASE_3_GATE_DECISION.md) |
| 4 Statistical baselines | Simple benchmark forecasters and their scores | **CONDITIONAL GO** | [PHASE_4_GATE_DECISION.md](PHASE_4_GATE_DECISION.md) |
| 5 Market-only ML | Machine-learning models vs the best baselines | Not started; specification PROPOSED | [PHASE_5_SPECIFICATION.md](PHASE_5_SPECIFICATION.md) |
| 6 News value | Does news add predictive value? | Not started | — |
| 7 Calibration and reliability | Probability calibration, shift analysis | Not started | — |
| 8a Dashboard (early) | Historical-replay dashboard over Phase 4 | Built 2026-12-17 | [PHASE_8A_DASHBOARD.md](PHASE_8A_DASHBOARD.md) |

"CONDITIONAL GO" means: allowed to proceed, but with named biases or unverified assumptions that must be disclosed with every downstream result (§24).

---

## 2. Core concepts and vocabulary

### 2.1 Market and time terms

| Term | Meaning in this project |
|---|---|
| **XNYS** | The New York Stock Exchange calendar, from the `exchange_calendars` library. It defines which days are trading **sessions**, including holidays and early closes. Weekday arithmetic is never used. |
| **Session** | One regular trading day on XNYS (09:30–16:00 New York time, or earlier on early-close days). |
| **Origin session, *t*** | The trading day whose close has happened when the forecast is made. |
| **Cutoff** | 20:00 New York time on the origin session. A forecast for origin *t* may use only information available at or before this instant. **PROVISIONAL** (D-003). |
| **Target session, *t+1*** | The next XNYS session after the origin. The thing being forecast. |
| **Early close** | A session that ends early (for example the day after Thanksgiving). Valid, but flagged. |
| **OHLCV** | Open, high, low, close prices and volume of one session. |
| **Split-adjusted** | Prices rescaled so a stock split does not look like a price crash. MarketPulse uses split-adjusted, **not** dividend-adjusted prices (D-006). |

### 2.2 Target terms

| Term | Formula | Plain meaning |
|---|---|---|
| **Range** `y_range_log` | `ln(H / L)` of the target session | How far apart the day's high and low were |
| **Gap** `y_gap_abs_log` | `abs(ln(O_target / C_previous))` | How far the open jumped from the previous close, ignoring direction |
| **Signed gap** `y_gap_signed_log` | `ln(O_target / C_previous)` | Same, with direction. Kept for analysis only, never a target. |
| **Display %** | `100 × (exp(y) − 1)` | Converts a log value into a percentage |
| **Threshold** `range_thr`, `gap_thr` | 227th smallest of the stock's last 252 valid values, up to and including *t* | This stock's "90th-percentile" level, computed from the past only |
| **Event** `y_range_event`, `y_gap_event` | `1` if target value `>` threshold (strictly), else `0` | "Unusually large for this stock" |

### 2.3 Data and research terms

| Term | Meaning |
|---|---|
| **Point-in-time** | Using only data that was actually available at the moment of the forecast. |
| **Look-ahead / leakage** | Accidentally using information from after the cutoff. The single most serious error in this project. |
| **FNSPID** | The Financial News and Stock Price Integration Dataset (Hugging Face). Source of all prices and news here. Snapshot `hf-bf9189c41527`. |
| **Timestamp class** | How trustworthy a news item's time is: `verified_observed_time`, `verified_publication_time_proxy`, `date_only_lagged`, or `unverified_research_only` (§8.6). |
| **Track R** | The historical research track on FNSPID (2010–2023). The primary track. |
| **Track P** | The Phase 0 forward pilot on CAT and KO. Preserved, not yet run (D-000). |
| **Mode A / Mode B** | Historical replay vs current live forecasting. Only Mode A exists; Mode B is blocked by D-022. |
| **`security_id`** | Stable identity of an issue: `TICKER#segment`, for example `AAPL#0` or `NET#1` (§7.3). Never the bare ticker. |
| **Universe** | The set of stocks studied. `mp-universe-liquid200-v1`: the 200 most liquid eligible stocks per year, 388 distinct issues over 2010–2023 (§7.4). |
| **Sample** | One row per (security, origin session): inputs at the cutoff plus the target-session labels. |
| **View** | A task-specific dataset, for example `range_continuous/market_only`. |
| **Partition** | Train, validation, calibration or test, assigned by **target session** (§8.8). |
| **Embargo session** | A session between partitions assigned to none of them, so adjacent partitions never share information. |
| **Baseline** | A simple, transparent forecaster (C0–C4, E0–E1) that any ML model must beat. |
| **Reason code** | A short machine-readable string explaining why a row was excluded or a forecast is missing, for example `insufficient_history`. |
| **Evidence status** | A stamp on every output saying whether it is real-data evidence or `SYNTHETIC - NOT PERFORMANCE EVIDENCE`. |
| **Fixture** | A small deterministic synthetic dataset (`src/marketpulse/datasets/fixtures.py`) used only for tests. |
| **Lineage / manifest** | A JSON file recording a build's inputs, config hashes, code version and output hashes. |
| **δ (delta)** | The equivalence margin: a 2% relative change in the primary loss (D-017). |

### 2.4 Claim tags

Project documents tag claims so readers can tell evidence from intention:

| Tag | Meaning |
|---|---|
| **REQ** | Required by the PRD |
| **VERIFIED** | Checked against data or a primary source |
| **ACCEPTED** | A decision that binds |
| **PROPOSED** | Recommended, not yet binding |
| **PROVISIONAL** | In use, but known to need evidence before it can be frozen |
| **UNRESOLVED** | Open; must not be turned into a code default |

---

## 3. Governance: decisions, gates and rules

### 3.1 Sources of truth, in order

1. [PRD.md](../PRD.md) v2.0. Its §4 formulas are corrupted; use the restatement in [01_PRD_AUDIT.md §10](planning/01_PRD_AUDIT.md).
2. [DECISION_LOG.md](decisions/DECISION_LOG.md). **Only ACCEPTED entries bind.**
3. [docs/planning/](planning/README.md): architecture, repository structure, data plan, research plan, risk register, checklist.
4. [CONTEXT.md](../CONTEXT.md) and the Phase 0 pilot configs `configs/forecast.yaml` and `configs/universe.yaml`. These two configs are **hash-frozen**: never edit them.

D-000 (ACCEPTED, by delegation) settles the conflict between the PRD and the Phase 0 pilot: the PRD governs. The pilot (18:00 cutoff, CAT/KO watchlist, 60-session threshold) is kept as Track P and will be re-versioned to the PRD definitions before it collects any data.

### 3.2 The decision log

Every material choice has an entry `D-NNN` with a status, rationale, evidence and alternatives. Key entries:

| Area | Decisions (status) |
|---|---|
| Precedence | D-000 PRD governs (ACCEPTED, delegated) |
| Time | D-003 cutoff 20:00 ET (PROVISIONAL); D-011 XNYS calendar (PROPOSED) |
| Targets | D-004 range, D-005 gap, D-006 split-adjusted basis, D-008 valid session (PROPOSED); D-007 order-statistic threshold k = 227 (ACCEPTED); D-034 open-price source (ACCEPTED, delegated) |
| Data | D-033 vintage seams (PROPOSED); D-036 issue identity = ticker + segment (ACCEPTED, amended); D-039 FNSPID date semantics (CONDITIONAL); D-044 Phase 2 bar rules (ACCEPTED, delegated); D-045 membership contract (ACCEPTED) |
| Universe | D-014 `liquid200-v1` (ACCEPTED, delegated); D-014v2 deny-list universe (PROPOSED, awaiting owner) |
| Splits and evaluation | D-015 partition dates (ACCEPTED); D-016 metrics (PROPOSED); D-017 δ = 2% (ACCEPTED, delegated); D-046 precision rule (PROPOSED) |
| Baselines | D-040 baseline config, D-041 static schedule, D-043 GARCH omitted (ACCEPTED, delegated); D-042 NumPy logistic regression (ACCEPTED, engineering) |
| Licensing | D-025 FNSPID treated as CC BY-NC 4.0, no article bodies (ACCEPTED); D-035 Massive training (UNRESOLVED, blocking) |
| Product | D-021 FastAPI + Streamlit (ACCEPTED); D-022 live providers (UNRESOLVED, blocks Mode B); D-023 sentiment model (PROVISIONAL, unused); D-047 dashboard dependencies, D-048 test-window visibility (ACCEPTED) |
| Engineering | D-019 data stack and its amendment (Polars instead of DuckDB, PROPOSED); D-037 PyYAML (ACCEPTED) |

"Delegated" means the owner asked the assistant to make the decision (2026-12-16). Those entries are marked as such, and a review of them exists: [DELEGATED_DECISIONS_REVIEW_2026-12-17.md](decisions/DELEGATED_DECISIONS_REVIEW_2026-12-17.md).

### 3.3 Phase gates

Each phase ends with a gate document that states GO, CONDITIONAL GO or NO-GO, with evidence, and lists what the next phase may and may not use. A phase may not start until the previous gate permits it. Phase 4 additionally has a programmatic gate check (`mp4.py precheck`, §17.4).

### 3.4 Hard rules (from [CLAUDE.md](../CLAUDE.md))

- Do not build a component whose blocking decisions are not ACCEPTED. Never turn an UNRESOLVED decision into a code default.
- **No look-ahead.** An input is usable for origin *t* only if `available_at_utc ≤ cutoff_utc(t)`.
- Range and gap stay separate in every dataset, model, metric and UI element.
- Never overwrite raw source fields. Every row exclusion is counted with a reason code.
- Chronological splits only. Never compute target statistics inside the locked test window.
- Never invent provider capabilities, data coverage or metric values. Every number cites a run manifest or a source.
- No secrets in files; use `MARKETPULSE_*` environment variables.
- No new dependency without a decision-log entry stating its purpose.

---

# Part II: How it works

## 4. System overview

### 4.1 Data flow

```text
FNSPID (Hugging Face snapshot hf-bf9189c41527)          SEC EDGAR company metadata
  full_history.zip (prices)  nasdaq_exteral_data.csv       (operating-company filter)
          │                          │                              │
          ▼  Phase 1                 ▼                              │
  data/raw/ (immutable, hash-verified)                              │
          │  stage: raw strings preserved                           │
          ▼                                                         │
  data/staged/ (Parquet)                                            │
          │  Phase 2: parse, identity segments, flags, universe ◄───┘
          ▼
  data/curated/  bars_daily · security master · universe membership · news (no bodies) · coverage
          │  Phase 3: samples → labels → thresholds/events → market features → news availability/features → views → splits
          ▼
  data/processed/phase3/  labels · features · datasets (views) · reports · lineage.json
          │  Phase 4: C0–C4, E0–E1 baselines; metrics; head-to-head; bootstrap CIs
          ▼
  reports/phase4/  predictions · metrics CSVs · diagnostics · run_manifest.json
          │  Phase 8a: build serving store (filter: nothing after 2021-12-30)
          ▼
  data/serving/<store_id>/  → FastAPI (127.0.0.1:8765) → Streamlit (127.0.0.1:8501)
```

### 4.2 Storage layers

| Layer | Path | Size (2026-12-17) | Tracked in Git? | Contents |
|---|---|---:|---|---|
| raw | `data/raw/` | 28 GB | No | FNSPID files as downloaded (read-only), SEC entity cache, Alpha Vantage IBM cross-check |
| staged | `data/staged/` | 1.8 GB | No | Parquet with raw strings preserved; news without bodies |
| curated | `data/curated/` | 119 MB | No | Phase 2 canonical tables |
| processed | `data/processed/` | 2.5 GB | No | Phase 3 build (`phase3/`) and fixture builds |
| serving | `data/serving/` | 149 MB | No | Dashboard store |
| reports | `reports/` | small | **Yes** | Audit outputs, gate evidence, Phase 4 metrics and predictions |
| manifests | `manifests/fnspid/` | small | **Yes** | FNSPID file hashes |

Everything under `data/` is gitignored and can be rebuilt from raw data plus code plus config.

### 4.3 Technology

| Concern | Choice | Why |
|---|---|---|
| Language | Python 3.11.9 | — |
| Dataframes | Polars 2.2.0, pyarrow 26.0.1 | DuckDB was the proposal (D-019), but Windows Application Control blocks its DLL on the development machine |
| Calendar | exchange_calendars 4.13.4 | Authoritative XNYS sessions (D-011) |
| Numerics | NumPy 2.4.6 | Logistic regression and metrics are implemented in NumPy; scikit-learn is not installed (D-042) |
| Config | PyYAML 6.0.5 | Versioned YAML configs (D-037) |
| API | FastAPI 0.168.1, uvicorn 0.58.0, pydantic 2.14.4 | Read-only prediction API (D-021, D-047) |
| UI | Streamlit 1.68.0, Altair 6.4.0, httpx 0.29.0 | Dashboard (D-021, D-047) |
| Tests | pytest | 274 tests |

---

## 5. The time model

Getting time right is what makes the forecasts honest, so this section is precise.

### 5.1 Rules

1. **Storage is UTC.** Every stored instant is `Datetime[us, UTC]`.
2. **The market clock is `America/New_York`.** Daylight-saving changes are handled by the IANA time zone, never by fixed offsets.
3. **Sessions come from XNYS** (`marketpulse.core.calendar`). Holidays, early closes and weekends come from the calendar.
4. **Cutoff** = 20:00:00 New York time on the origin session, converted to UTC. Because New York is UTC−4 in summer and UTC−5 in winter, the cutoff falls on the **next UTC calendar day**: 00:00Z in summer, 01:00Z in winter.
5. **The boundary is inclusive**: `available_at_utc ≤ cutoff_utc`. A record stamped exactly at the cutoff is usable; one microsecond later belongs to the next origin.
6. **Target session** = the next XNYS session after the origin, looked up in the calendar.

### 5.2 Worked examples

| Origin (local) | Season | Cutoff (UTC) | Target session | Note |
|---|---|---|---|---|
| Fri 2019-06-14 | EDT (UTC−4) | 2019-06-15 00:00Z | Mon 2019-06-17 | Weekend skipped |
| Wed 2021-11-24 | EST (UTC−5) | 2021-11-25 01:00Z | Fri 2021-11-26 | Thanksgiving skipped; target is an early close |
| Thu 2021-12-30 | EST | 2021-12-31 01:00Z | Fri 2021-12-31 | Last visible origin in the dashboard |

### 5.3 Why 20:00 is PROVISIONAL

The cutoff assumes the day's final bar and the day's news are available by 20:00 ET. That has not been measured (Phase 1 gate G4 BLOCKED: no live provider credentials). FNSPID bars carry no source timestamp, so every sample records `origin_bar_availability = unverified_no_source_timestamp`. The architecture notes that NYSE Daily TAQ typically arrives around 20:30 ET, after this cutoff.

---

## 6. Phase 1: data sources and feasibility audit

Phase 1 asked: which data can honestly support this research? It audited, it did not model. Scripts are in `scripts/phase1/`; outputs in `reports/phase1/` and the reports listed below.

### 6.1 Sources examined

| Source | Use | Outcome |
|---|---|---|
| **FNSPID** `full_history.zip` | Historical daily OHLCV | Selected for Track R (about 29.6 GB snapshot in total) |
| **FNSPID** `nasdaq_exteral_data.csv` | Historical news headlines | Selected, CONDITIONAL. It is a superset of `All_external.csv`, which is not used (D-039) |
| Alpha Vantage (public demo key, IBM only) | Independent price cross-check | Used for one ticker |
| Massive (formerly Polygon.io) | Possible live prices and news | BLOCKED: no key; its terms forbid ML training without permission (D-035) |
| Tiingo | Possible news-availability comparator | BLOCKED: no key; internal use only |
| Alpaca, Stooq | — | Unreachable from this network (DNS filter, bot challenge) |

### 6.2 Key findings

| Finding | Number | Source |
|---|---|---|
| Range target constructable | 27,423,084 of 29,677,722 price rows (92.4%) | DATA_SOURCE_DECISION_LOG.md, G1 |
| FNSPID vs Alpha Vantage IBM `ln(H/L)` | Agree within 1e-4 on 99.77% of 6,079 sessions | same |
| Ticker-tagged news that is date-only | 98.56%; 0 verified clock times | same, G3 |
| Publisher-page timestamp verification | 24 of 24 fetches returned HTTP 403 | same |
| Price-file "vintage seams" (two download batches spliced) | Gap voided after 2020-04-01, 2020-06-19, 2020-07-02 (D-033) | FNSPID_PRICE_AUDIT.md |
| FNSPID open vs Alpha Vantage open | Differ by > 0.1% on 17–19% of 2006–2008 sessions (D-034) | D-034 |

### 6.3 Consequences for the design

- **News can only be used as a lagged, date-only family.** Because news dates have no reliable time of day, an article dated *D* becomes usable only at the cutoff of the next session strictly after *D*. This rule is safe for any time-zone interpretation between −12 h and +14 h ([NEWS_TIMESTAMP_AUDIT.md](../reports/NEWS_TIMESTAMP_AUDIT.md) §3).
- **Strict point-in-time news is NO-GO** on FNSPID.
- **Licensing:** FNSPID is treated as CC BY-NC 4.0 (non-commercial, attribution, no article bodies). A public dashboard is NO-GO under current licences; owner-only local replay is the narrowest honest mode ([LICENSING_REVIEW_REGISTER.md](../reports/LICENSING_REVIEW_REGISTER.md)).

---

## 7. Phase 2: canonical tables and the research universe

Phase 2 turns the staged FNSPID files into clean, validated tables that satisfy the Phase 3 input contract. Code: `src/marketpulse/phase2/canonical.py`; entry point `scripts/phase2/build_canonical.py`; config `configs/phase2/fnspid_canonical_v1.yaml`.

### 7.1 Price parsing

- Raw strings are kept in `raw_*` columns; parsed values are new columns. Nothing is overwritten.
- Tickers are upper-cased: 259 archive files have lower-case names (for example `nvda.csv`), with no collisions.
- Rows before 2008-01-02 are excluded (history is needed from 2008 for the 2010 universe year): 10,332,521 of 29,677,722 rows.

### 7.2 Flags on bars

| Flag | Rule | Effect | Count |
|---|---|---|---:|
| `basis_break_before` | Session immediately after a vintage seam date | Gap label voided (the price basis changed overnight) | 1,028 rows |
| `adjustment_verified = false` | An unexplained split-like price jump | Range and gap labels both blocked | 845 rows |
| `dividend_ex` | Inferred from a step in the `adj close` ratio | Informational only; never used for forecast status (look-ahead) | 13,745 rows |
| `source_timestamp` | Always null for FNSPID | Origin-bar finalisation is unverifiable | all rows |

### 7.3 Issue identity (D-036)

FNSPID price files are keyed by ticker only, and no point-in-time listing source was obtainable. So:

- `security_id = '<TICKER>#<segment>'`.
- A new segment starts wherever consecutive bars are more than **90 calendar days** apart. Example: NET (one company until 2018-02-28, another listed from 2019-09-13) becomes `NET#0` and `NET#1`.
- The security master (`reference/security_ticker_history`) records each segment's ticker validity dates.
- Renames across different tickers (FB → META) cannot be linked. This is a documented limitation.

### 7.4 Universe selection (D-014, `mp-universe-liquid200-v1`)

For each year 2010–2023, on the first session of the year:

1. Candidates: every issue with at least 252 valid sessions before the rank date.
2. Liquidity: median dollar volume (`close × volume`) over the last 252 valid sessions. This is split-invariant.
3. Exclusions:
   - `stale`: not traded within 10 days before the rank date;
   - `implausible_dollar_volume`: median above $100B a day (catches an index-like "FTAI" series);
   - `not_operating_company_in_edgar`: not listed as an operating company in **today's** SEC EDGAR ticker map, or SIC code 6221 (commodity/volatility ETPs such as GLD, USO, UVXY).
4. The top 200 remaining issues become members for that calendar year.

Result: 2,800 membership rows (200 × 14 years), **388 distinct issues** (387 tickers). Only dollar volume and history before each rank date are used, so universe selection does not look ahead at returns.

**Known flaw.** Step 3's EDGAR check uses the *current* ticker map, so liquid companies that were later acquired, renamed or delisted are excluded (for example ATVI, ANTM, CTXS, FB). This creates survivorship bias. The review proposes D-014v2, a deny-list of known fund/ETF tickers instead ([review §1](decisions/DELEGATED_DECISIONS_REVIEW_2026-12-17.md)). It is awaiting the owner.

### 7.5 News canonicalisation

- Only ticker-tagged records of universe tickers are kept, mapped to the issue segment valid on the record's date.
- **No article bodies are stored anywhere** (D-025). Titles, publisher, URL and date are kept.
- Class map (D-039): midnight-placeholder and round-hour timestamps → `date_only_lagged`; clock-time timestamps → `unverified_research_only` (not predictive).
- Coverage intervals: each issue is "covered" 2009-04-08 to 2023-12-28 **for the `date_only_lagged` class only**. This assumes the crawl was complete (PROVISIONAL).

### 7.6 Outputs (`data/curated/`, from [PHASE_2_GATE_DECISION.md](PHASE_2_GATE_DECISION.md))

| Table | Rows |
|---|---:|
| `market/bars_daily` | 1,342,872 |
| `reference/security_ticker_history` | 388 |
| `reference/universe_membership` | 2,800 |
| `news/articles` | 1,314,130 |
| `news/coverage_intervals` | 388 |

Reports: `reports/phase2/phase2_manifest.json`, `validation_summary.json`, `universe_by_year.csv`, `universe_exclusions_*.csv`.

---

## 8. Phase 3: the forecasting dataset

Phase 3 builds one labelled sample per (security, origin) and splits it into task-specific views. Orchestration: `src/marketpulse/datasets/pipeline.py::build_all`. The stages run in this order:

```text
prepare_bars → build_samples → attach_labels → attach_events (thresholds)
  → market_features → assign_partition → assign_availability (news) → news_features → build_views → write + lineage
```

### 8.1 Input contract

`datasets/contracts.py::Phase3Inputs.checked(...)` validates the five Phase 2 tables (bars, security master, news, coverage, membership) before anything runs. Schema violations raise `ContractError`. Data-quality problems are not errors at this stage; they become reason codes.

### 8.2 Bar preparation and validity (D-008)

`labels/targets.py::prepare_bars`:

- Identical duplicate bars are collapsed; conflicting duplicates are quarantined.
- A bar is **valid** when it is on the XNYS calendar, O/H/L/C are present and positive, OHLC is consistent (relative tolerance 1e-6), volume is positive, it is not a stale repeat, and its adjustment is verified.
- Invalid bars get a reason code: `off_calendar`, `conflicting_duplicate`, `null_field`, `nonpositive_price`, `ohlc_inconsistent`, `zero_volume`, `stale_repeat`, `adjustment_unverified`.
- Missing sessions are never forward-filled.

### 8.3 Samples

`datasets/samples.py::build_samples` creates one row per security per origin session on which the security has a bar, restricted to its universe-membership interval (D-045). Bars outside membership still feed history (rolling windows, thresholds).

Each sample carries:

- `sample_id` = first 20 hex characters of `sha256(security_id | origin | target | target_definition_version)`. Deterministic.
- `forecast_cutoff_at` (UTC), `target_session`, scheduled open and close, `target_is_early_close`.
- `ticker` effective on the origin date, with `ticker_mapping_status` (`effective_dated`, `ambiguous_mapping`, `no_effective_mapping`). A missing mapping never silently drops the sample.
- `origin_bar_availability` (always `unverified_no_source_timestamp` for FNSPID).

### 8.4 Labels

`labels/targets.py::attach_labels` computes the target-session values (§2.2):

- **Range:** null if the target bar is missing or invalid (`range_label_reason`).
- **Gap:** also null if the previous session's bar is missing or invalid, or if `basis_break_before` is set on the target bar (`gap_label_reason`: `gap_prev_session_missing`, `gap_prev_bar_invalid`, `gap_basis_break`).
- `y_range_pct` and `y_gap_pct` are display transforms of the realised labels.

### 8.5 Thresholds and events (D-007)

`labels/thresholds.py`:

- For origin *t*, take the stock's **252 most recent valid observations with session ≤ t**. The target session can never contribute.
- Threshold = the **227th smallest** (k = ⌈0.9 × 252⌉). With fewer than 252 valid observations the threshold is **null**; a shorter window is never used.
- Event = `y > threshold`, strictly; a tie gives 0. Null if the threshold or the target is null.
- Persisted per row: `threshold_policy`, method, k, lookback, window start and end.
- Sensitivity variants are written separately: `p90_linear_type7` (linear-interpolated 90th percentile) and `p95_order_statistic` (k = 240).

By construction, events happen about 10% of the time. Real non-test event rates: range 10.14%, gap 10.47% (Phase 3 gate §6).

### 8.6 Market features (62 columns)

`features/market.py`. Every rolling window counts valid sessions of that security and **ends at the origin *t***. Nothing is imputed: a short history gives null.

| Group | Features |
|---|---|
| History | `n_valid_sessions` |
| Returns | `close_return_{1,5,20,60}` = `ln(C_t / C_{t−k})`; null across an adjustment-basis break; `intraday_return` = `ln(C_t / O_t)` |
| Origin values | `intraday_log_range` = `ln(H_t / L_t)`; `signed_overnight_gap`, `abs_overnight_gap` |
| Range statistics | `range_log_{mean,median,std,max,p90}_{5,20,60,252}` |
| Gap statistics | `gap_abs_log_{mean,median,std,max,p90}_{5,20,60,252}` |
| Volume | `log_volume`, `volume_change_1`, `log_volume_{mean,std}_{20,60}`, `volume_ratio_{20,60}`, `volume_z_{20,60}` |
| Flags | `origin_split_event`, `origin_dividend_ex`, `origin_high_eq_low` |

Omitted by design: benchmark context (D-026 UNRESOLVED) and sector context (no point-in-time mapping).

### 8.7 News availability and news features

`news/availability.py::assign_availability` gives every article an `available_at` instant and the first origin at which it may be used:

| Effective class | `available_at` | Predictive? |
|---|---|---|
| `verified_observed_time` | `max(first_observed_at, provider_published_at)` | yes |
| `verified_publication_time_proxy` | `provider_published_at` | yes |
| `date_only_lagged` | cutoff of the **next XNYS session strictly after** `source_date` | yes |
| `unverified_research_only` | — | no |

- A claimed class without its evidence is **demoted** to `unverified_research_only` with a `demotion_reason`. Articles with no mapped security are demoted as `unmapped_security`.
- `eligible_origin_session` = the first origin whose cutoff is at or after `available_at`.
- `ingested_at` (when we downloaded it) is **never** used as an availability time.
- Duplicate groups: `sha1(normalize_url(url))`, or the normalised title when there is no URL. Duplicates are kept and counted.

Example of the date-only rule: an article dated Friday becomes eligible at Monday's cutoff. One dated Sunday before a Monday holiday becomes eligible at Tuesday's cutoff.

`news/features.py::news_features` aggregates, per availability class (never merged), over windows of 1, 5 and 20 sessions covering `(cutoff(t−w), cutoff(t)]`:

- `news_{p}_count_w`, `news_{p}_dupgroups_w`, `news_{p}_publishers_w`;
- `news_{p}_coverage_status_w`: `observed`, `zero_eligible`, `coverage_missing` or `ingestion_failure`. Counts are null unless the status is `observed` or `zero_eligible`, so "no coverage" is never confused with "no news";
- `news_{p}_hours_since_last_20`, `news_{p}_activity_ratio_20`.

Prefixes: `obs`, `pubt`, `dlag`. Sentiment and embeddings are **not built** (D-023: no approved NLP model).

On real data only the `dlag` family has rows. The two verified-time families are all `coverage_missing`, because FNSPID cannot supply those classes.

### 8.8 Views, partitions and embargo

**Views** (`datasets/views.py::build_views`): 4 target families × {`market_only`, `news_only`, `market_news`}, with the news views split by availability class. Each view drops rows ineligible for its target, with a reason code, and a common-sample manifest records which samples appear in every view.

**Partitions** (`datasets/splits.py`, config `configs/splits/split_v1.yaml`, FROZEN, D-015), by **target session**. All securities on one target session share a partition.

| Partition | Target sessions | Purpose |
|---|---|---|
| train | 2010-01-04 to 2018-12-28 | Fitting |
| validation | 2019-01-02 to 2020-06-29 | Model choice (includes the 2020 COVID shock) |
| calibration | 2020-07-01 to 2021-12-30 | Reserved for probability calibration (Phase 7) |
| test | 2022-01-03 to 2023-12-28 | Final, locked evaluation |
| embargo (`unassigned_unfrozen`) | 2018-12-31, 2020-06-30, 2021-12-31 | Assigned to no partition |

`require_final` refuses to run if any boundary is not ACCEPTED.

### 8.9 Outputs (`data/processed/phase3/`)

```text
labels/samples_labels.parquet           all samples, labels, thresholds, partition (no feature columns)
labels/events_<policy>.parquet          sensitivity event labels
features/market.parquet                 62 market features keyed by security_id + session_date
features/news_<class>.parquet           news features per availability class
news/articles_assigned.parquet          availability, eligibility, dup groups (no titles)
datasets/<family>/<view>[/<class>].parquet
reports/  exclusions.csv · common_sample_manifest.csv · duplicate_bars.csv · news_timestamp_classes.csv
          label_summary_non_test.csv · feature_missingness.csv · split_manifest.json
lineage.json                            deterministic content + content_sha256 + run timestamp
```

The label summary deliberately **excludes the test partition**: no target statistic is ever computed inside the locked window before the unlock.

Real build (dataset version `mp-dataset-v1-track-r`, lineage `959966b9…`): **697,107 samples**, 388 issues, origins 2010-01-04 to 2023-12-27.

---

## 9. Phase 4: statistical baselines

Phase 4 measures how well simple, transparent forecasters do, so any later ML model has an honest bar to clear. Code: `src/marketpulse/baselines/`; config `configs/baselines/baselines_v1.yaml` (ACCEPTED before any real fit); runner `scripts/phase4/mp4.py`. Only the `market_only` views are used: **no news enters Phase 4**.

### 9.1 Continuous baselines (range and gap separately)

Let *y_t* be the origin-session value of the series (`intraday_log_range` for range, `abs_overnight_gap` for gap).

| Id | Name | Forecast of *y_{t+1}* |
|---|---|---|
| C0 | Persistence | *y_t*. Null if *y_t* is invalid; never forward-filled. |
| C1 | Trailing mean, w ∈ {5, 20, 60} | Mean of the last *w* valid values (Phase 3 rolling feature) |
| C2 | Trailing median, w ∈ {20, 60} | Median of the last *w* valid values |
| C3 | EWMA, span ∈ {5, 20} | α = 2/(span+1); `s_0 = x_0`, `s_k = (1−α)·s_{k−1} + α·x_k` over valid observations; invalid sessions skipped; null until *span* valid observations exist |
| C4 | HAR-inspired regression (not HAR-RV) | `z = ln(y + ε)`, ε = 0.5 × smallest positive training *y*. Pooled OLS of *z_{t+1}* on *z_t*, mean of *z* over 5, mean of *z* over 22. Forecast `exp(ẑ) − ε` (median retransform, primary), clipped at 0. Variant: Duan smearing. |

### 9.2 Event baselines

| Id | Name | Probability |
|---|---|---|
| E0 trailing | Raw frequency | Share of events among the last 252 labels whose target session ≤ *t*. Null with fewer than 252. |
| E0 smoothed | Beta(1, 9) prior | `(events + 1) / (n + 10)` over the same labels; defined even when n = 0 (prior mean 0.10) |
| E1 | L2 logistic regression (IRLS, NumPy) | Four features: origin value ÷ threshold, 5-session mean ÷ threshold, 20-session mean ÷ threshold, `volume_z_20`. Training-median imputation plus a missing indicator; training mean/std scaling; penalty C = 1. |

### 9.3 Fitting schedule (D-041)

**Static**: C4 and E1 are fitted **once**, on train rows only (target sessions ≤ 2018-12-28). Validation and test are evaluation-only. The calibration partition is not used in Phase 4. The fit diagnostics (`reports/phase4/diagnostics/fits.json`) record `train_target_session_max = 2018-12-28` for every fit.

### 9.4 Metrics and comparisons

| Kind | Metrics |
|---|---|
| Continuous | **MAE** (primary), RMSE; pooled, macro (per-security average) and per-security |
| Events | **Brier**, log loss (clip 1e-15), PR-AUC (primary set); ROC-AUC; 10-bin equal-mass reliability tables; precision/recall/F1 at a threshold chosen on validation (max F1) |

**Head-to-head comparison** (`baselines/compare.py`, `evaluate.py::_head_to_head`):

1. Use **common rows** only (rows every compared model forecast).
2. For each date, compute the mean loss difference between the model and the reference (C0 for continuous tasks, E0-smoothed for events).
3. Build a 95% CI with a **stationary block bootstrap** over dates (mean block length 20, 1,000 draws, seed 20261216), which respects day-to-day dependence.
4. **Difference verdict:** `better` if the CI is entirely below 0, `worse` if entirely above, else `no_significant_difference`.
5. **Equivalence verdict** (reported separately, D-017): `equivalent_within_delta` is true if the CI of the *relative* difference lies inside ±2%.

### 9.5 Coverage accounting

For every task, model and partition, forecasts plus reason-coded non-forecasts equal all eligible rows. This is tested, and reported in `coverage_and_exclusions.csv`.

### 9.6 Outputs (`reports/phase4/`)

| File | Contents |
|---|---|
| `predictions/<TASK>.parquet` | Every model's forecast per sample, with a reason when null |
| `baseline_metrics_continuous.csv`, `baseline_metrics_events.csv` | Metrics per task × partition × model |
| `baseline_head_to_head_*.csv` | Comparisons with CIs and verdicts |
| `per_security_metrics.csv` | Per-security results |
| `forecast_errors_*.parquet` | Row-level errors for continuous tasks |
| `coverage_and_exclusions.csv` | Coverage reconciliation |
| `diagnostics/fits.json`, `diagnostics/reliability_tables.csv` | Fit diagnostics, reliability tables |
| `precheck.json`, `run_manifest.json` | Gate check result; run lineage (content SHA-256 `475cdeed…`) |

Every output carries an `evidence_status` stamp. Model cards are in [docs/phase4/model_cards/](phase4/model_cards/README.md). Results are summarised in §23.

---

## 10. Phases 5–7: ML, news value and reliability (done)

Specifications: [PHASE_5_SPECIFICATION.md](PHASE_5_SPECIFICATION.md) v1.1, [PHASE_6_SPECIFICATION.md](PHASE_6_SPECIFICATION.md) and [PHASE_7_SPECIFICATION.md](PHASE_7_SPECIFICATION.md), all ACCEPTED by delegation. Results: the three gate documents and [FINAL_REPORT.md](FINAL_REPORT.md).

- **Phase 5:** M1 (ridge / logistic, NumPy) and M2 (LightGBM) on feature sets F1 and F2. Selection used rolling-origin folds plus VAL, with no test rows; it chose M2_F2 for every task. The model is compared with the validation-chosen references C3, C2 and E1.
- **Phase 6:**
  - A = the frozen Phase 5 model; B = news + calendar; C = A + 13 N1 news-activity features.
  - B and C use the same learner as A.
  - P1–P4 test C vs A with Holm and TOST at δ = 2%.
- **Phase 7:**
  - Static Platt and isotonic calibration, plus a split-conformal q90 offset, all fitted on the calibration partition.
  - Online arms: online Platt and ACI.
  - H5 (online vs static) and H4 (high vs other regime), plus shift reports.
- **Test access:** once, jointly for the three phases (D-052), through `scripts/research/unlock_test.py`. It was used on 2026-12-25 and logged to `reports/phase5/test_access_log.jsonl`. That entry also permits the dashboard's test window (§11.5).
- **Pipeline:** `mp5.py precheck` → `select` → `scripts/research/run_to_freeze.py` → `unlock_test.py`. Each stage commits its outputs, so every manifest records `dirty: false`.

---

## 11. Phase 8a: the dashboard and API

Full detail: [PHASE_8A_DASHBOARD.md](PHASE_8A_DASHBOARD.md). This section explains how it works.

### 11.1 Architecture (D-021)

```text
reports/phase4 + data/processed/phase3 + data/curated
   │  scripts/phase8/build_serving_store.py      guard 1: nothing after visible_until is written
   ▼
data/serving/<store_id>/  + CURRENT pointer
   │  src/marketpulse/serving/                   guard 2: every query clamps or refuses later dates
   ▼
FastAPI src/marketpulse/api/app.py  /api/v1      guard 3: HTTP 409 for dates after visible_until
   │  HTTP only (the UI never reads files)
   ▼
Streamlit app/Home.py + app/pages/               date picker capped at visible_until
```

Both servers bind to **127.0.0.1 only**. The launcher refuses any other host, because the licences allow owner-only use.

### 11.2 Serving store

Built by `serving/build.py::build_store` from `configs/dashboard/v1.yaml`. Store id `<universe>-p4-<Phase 4 hash[:10]>-vis-<visible_until>`, currently `mp-universe-liquid200-v1-p4-475cdeed4a-vis-2021-12-30`.

| Table | Rows | Contents |
|---|---:|---|
| `forecasts` | 5,362,701 | Long format: one row per sample × task × configured model; origin ≤ 2021-12-30 |
| `samples_meta` | 596,907 | Cutoff, target session, early close, ticker status, thresholds |
| `outcomes` | 596,707 | Realised labels; **target** ≤ 2021-12-30 |
| `bars` | 1,189,566 | Display OHLCV and data-quality flags |
| `news` | 1,027,414 | Headline, publisher, URL, date, class, eligibility (no bodies) |
| `securities` | 2,400 | Membership, clamped to the visible window |
| `metrics/*.csv` | — | Copies of the Phase 4 aggregate CSVs |
| `manifest.json` | — | Input hashes, `visible_until`, models, caveats, table hashes |

Models served: range C3 EWMA-5 (primary) with C4 and C0 alongside; gap C2 median-20 with C0; both events E1 with E0-smoothed.

### 11.3 Service layer and card status

`serving/queries.py` holds pure functions (`forecast_cards`, `history`, `news_at`, `market`, `outcome`, `reliability`, `list_securities`, `health`). `serving/replay.py` builds the "information available at the cutoff" bundle and keeps the outcome separate.

Card status (`serving/status.py`):

| Status | Rule | Display |
|---|---|---|
| Unavailable | No value from the primary model | "No forecast" plus the reason code; **never a number** |
| Degraded | Value exists, but the target session is an early close or the ticker mapping is not effective-dated | Number plus warnings |
| Valid | Otherwise | Number |

Target-day attributes such as an inferred dividend ex-date never affect status (that would be look-ahead). Caveats that apply to every row (unverified bar finalisation, survivorship, date-only news) are shown in a banner.

### 11.4 API endpoints (`/api/v1`, GET only)

`system/health`, `securities?as_of=`, `forecast/{id}?origin=`, `forecast/{id}/history?start=&end=`, `risk/{id}?origin=`, `news/{id}?origin=&window=`, `market/{id}?start=&end=`, `replay/{id}?origin=`, `outcome/{id}?origin=`, `reliability`, `reliability/{id}?as_of=`.

Every response is wrapped in an envelope: `mode`, `as_of`, `visible_until`, `evidence_status`, `store_id`, `caveats`, `data`. Errors: **404** unknown security or a non-sample origin (weekend, holiday, not a member), **422** malformed date, **409** date after `visible_until`. Security ids contain `#`, which must be URL-encoded as `%23`.

### 11.5 Pages

| Page | What you see |
|---|---|
| Overview (`Home.py`) | Date and security pickers; four separate risk cards; data freshness; recent per-security reliability |
| Equity detail | Price with high-low band; range and gap forecast vs realised; event probabilities with event markers; news context; data-quality flags |
| Watchlist | Up to 12 securities × four forecasts at one origin; saved to `data/dashboard/watchlist.json` |
| Historical replay | (1) inputs at the cutoff, (2) forecast, (3) outcome, hidden until you toggle it |
| Model reliability | Phase 4 aggregate metrics by partition, head-to-head CIs and verdicts, reliability tables, coverage |
| Data and limits | Sources, licences, store lineage, gate status, limitations |

### 11.6 Visibility policy (D-048)

Nothing dated after **2021-12-30** is served: no bars, forecasts, outcomes, news or membership from the test window. This keeps 2022–2023 per-stock outcomes out of sight until Phase 5's one-time test unlock, so they cannot influence Phase 5 choices. Phase 4's published aggregate test metrics remain visible.

The forecast made at the last visible origin (2021-12-30) is shown, but its target (2021-12-31) is past the boundary, so its outcome returns 409.

To lift the boundary: `build_serving_store.py --unlock-test`. It exits 3 unless `reports/phase5/test_access_log.jsonl` contains a JSON entry with `utc`, `revision` and `preregistration_sha256`, and it appends its own use to `reports/phase8/unlock_log.jsonl`.

---

## 12. Leakage prevention, lineage and reproducibility

### 12.1 Controls

| Risk | Control | Where |
|---|---|---|
| Using tomorrow's data today | Every window ends at *t*; availability `≤ cutoff`, inclusive | `features/market.py`, `news/availability.py` |
| Wrong next day | Target from the XNYS calendar | `core/calendar.py` |
| Wrong time zone / DST | IANA `America/New_York`; tested across DST changes | `core/calendar.py::cutoff_utc` |
| News dated before true publication | Date-only news waits for the next session's cutoff | D-039 |
| Download time mistaken for publication time | `ingested_at` never used | `news/availability.py` |
| Threshold contains its own target | Window limited to sessions ≤ *t* | `labels/thresholds.py` |
| Short history silently used | Null threshold or feature, never a shorter window | thresholds, features |
| Fitting on evaluation data | Fit rows restricted to the train partition | `baselines/evaluate.py` |
| Peeking at the test window | Label summaries exclude test; dashboard hides post-2021 data | `pipeline.py`, D-048 |
| Price-basis jumps | Seams void the gap; unverified adjustments block labels | Phase 2 flags |

### 12.2 Evidence

| Evidence | Result | Source |
|---|---|---|
| Phase 3 real-data leakage audit: 12 real issues × 3 origins × {truncated inputs, poisoned future bars and articles} × {market, 3 news tables} | 24 of 24 identical | `reports/phase3/real_leakage_check.json` |
| Mutation check: a one-session look-ahead injected into market features | Detected | Phase 3 gate §10 |
| Labels re-derived independently in SQLite SQL | 0 mismatches on 1,029 bars | Phase 3 leakage audit |
| Threshold re-derived in SQL (`ORDER BY … OFFSET 226`) | Matches on 40 sampled origins | same |
| Phase 4 chronology and truncation suites | Pass; 3 of 3 injected leaks detected | Phase 4 gate §9 |
| Dashboard defence tests on a deliberately leaky store | Pass; 4 of 4 removed guards caught | PHASE_8A_DASHBOARD.md |

### 12.3 Lineage and determinism

- **Logical hashes** (`lineage/manifest.py::logical_hash`) hash table *content*, independent of file layout.
- **`code_version`** is a hash of the source tree, recorded in every manifest. Adding any code under `src/` changes it.
- **Config hashes:** every config's SHA-256 is recorded.
- **Content SHA-256:** each phase hashes its deterministic content block (everything except timestamps). Two builds of the same inputs give the same hash:

| Phase | Content SHA-256 | Rebuild check |
|---|---|---|
| 2 | `7de1d79f…5c1b` | Two builds identical |
| 3 | `959966b9…83ce` | 36 of 36 outputs identical |
| 4 | `475cdeed…bc60` | 14 of 14 outputs identical |

Phase 4 also records the Git revision and whether the working tree was dirty. The published run says `dirty: true` (§25).

---

## 13. A single forecast traced end to end

AAPL (`AAPL#0`), origin **Friday 2019-06-14**. Values from the real serving store via the API.

1. **Calendar.** The origin is an XNYS session. The cutoff is 20:00 EDT, which is **2019-06-15 00:00:00Z**. The next session is **Monday 2019-06-17**.
2. **Membership.** AAPL is a 2019 universe member (rank 2 by median dollar volume on the rank date).
3. **Inputs (Phase 3).** Bars up to 2019-06-14 only: rolling range and gap statistics, returns, volume. News: only articles whose `eligible_origin_session ≤ 2019-06-14`. None exist for AAPL then, because FNSPID only has AAPL headlines for March–June 2020. No Phase 4 model uses news anyway.
4. **Threshold.** The 227th smallest of AAPL's last 252 valid ranges up to 2019-06-14: `range_thr` = 3.435% in display units.
5. **Forecasts (Phase 4 predictions):**

   | Card | Model | Value | Reference models |
   |---|---|---|---|
   | Expected intraday range | C3 EWMA-5 | 1.738% (log 0.01723) | C4 1.792%, C0 1.729% |
   | Expected gap size | C2 median-20 | 1.038% | C0 1.357% |
   | P(unusual range) | E1 | 3.70% | E0-smoothed 12.60% |
   | P(unusual gap) | E1 | 7.13% | — |

   All four are **Valid**.
6. **Outcome (only after the target session):** realised range 1.452%, gap 0.083%; neither event occurred. One outcome says nothing about forecast quality; aggregate evidence is in §23.

---

# Part III: Reference

## 14. Repository layout

```text
PRD.md, CONTEXT.md, CLAUDE.md, README.md, CHANGELOG.md, MarketPulse_Project_Guide.md (original proposal)
pyproject.toml          project metadata, deps, optional [dashboard] group, pytest config (pythonpath = src)
src/marketpulse/        the Python package (§15)
app/                    Streamlit UI: Home.py, pages/, dashlib/ (client.py, components.py)
configs/                versioned YAML (§16); forecast.yaml and universe.yaml are frozen Phase 0 pilot configs
scripts/                command-line entry points (§17): phase1/, phase2/, phase3/, phase4/, phase8/
tests/                  unit/, integration/, leakage/, conftest.py, phase4_support.py, serving_support.py
reports/                Phase 1–4 evidence, audits/, review/ (D-014/D-017 review evidence)
docs/                   gate decisions, data dictionary, dataset card, leakage audit, Phase 5 spec,
                        dashboard doc, this handbook; planning/, decisions/, phase4/model_cards/
manifests/fnspid/       FNSPID file hashes for snapshot hf-bf9189c41527
claude-prompts/         the phase specifications given to the assistant (Phase 3, Phase 4, …)
data/                   gitignored: raw/, staged/, curated/, processed/, serving/, dashboard/
logs/                   gitignored scratch output
graphify-out/           knowledge-graph output of the graphify tool (optional)
.claude/skills/         Claude Code project skills; .agents/skills/ is the earlier Codex skill pack
```

## 15. Python package reference

### `marketpulse.core`

| Module | Purpose | Key objects |
|---|---|---|
| `calendar.py` | XNYS sessions and cutoff arithmetic | `session_dates`, `is_session`, `next_session`, `previous_session`, `is_early_close`, `cutoff_utc`, `session_open_close_utc`, `session_table`, `is_us_eastern_dst` |
| `config.py` | Load YAML and record its SHA-256 | `load_config` → `LoadedConfig(path, data, sha256)` |
| `logging.py` | Structured JSON logs (never secrets or article text) | `get_logger`, `event` |

### `marketpulse.audit` (Phase 1 checks, reused later)

| Module | Purpose |
|---|---|
| `timestamps.py` | Parse FNSPID `Date` strings; classify as midnight placeholder, round hour or clock time |
| `ohlc.py` | OHLCV validity flags and target constructability |
| `corporate_actions.py` | Split-like jumps, adjusted-close ratio steps, vintage seams |
| `dedup.py` | URL/title normalisation, MinHash near-duplicate detection |

### `marketpulse.providers` (Phase 1)

| Module | Purpose |
|---|---|
| `massive.py` | Minimal Massive REST client for smoke tests; redacts keys from logged URLs |
| `latency.py` | First-observed news capture store and cutoff-completeness analysis |

### `marketpulse.phase2`

| Module | Purpose |
|---|---|
| `canonical.py` | `parse_prices`, `assign_segments`, `security_master`, `ranking_table`, `universe_membership`, `canonical_bars`, `canonical_news`, `coverage_intervals` |

### `marketpulse.datasets`, `labels`, `features`, `news`, `lineage` (Phase 3)

| Module | Purpose |
|---|---|
| `datasets/contracts.py` | `Phase3Inputs.checked`: the input contract |
| `datasets/samples.py` | `build_samples` |
| `datasets/splits.py` | `assign_partition`, `split_manifest`, `require_final` |
| `datasets/views.py` | `build_views`, exclusion reasons |
| `datasets/pipeline.py` | `build_all`: the whole Phase 3 build |
| `datasets/fixtures.py` | Synthetic fixture universe for tests |
| `labels/targets.py` | `prepare_bars`, `attach_labels` |
| `labels/thresholds.py` | `ThresholdPolicy`, `trailing_thresholds`, `attach_events` |
| `features/market.py` | `market_features`, `attach_market_features`, `feature_columns` |
| `news/availability.py` | `assign_availability` |
| `news/features.py` | `news_features` |
| `lineage/manifest.py` | `logical_hash`, `code_version` |

### `marketpulse.baselines` (Phase 4)

| Module | Purpose |
|---|---|
| `continuous.py` | C0–C4, `fit_c4`, `predict_c4` |
| `events.py` | `e0_frequency`, `fit_e1`, `predict_e1` |
| `history.py` | Per-security history at the origin, EWMA, HAR regressors |
| `metrics.py` | `mae`, `rmse`, `brier`, `log_loss`, `roc_auc`, `average_precision`, `reliability_table`, threshold selection |
| `compare.py` | `common_ids`, `coverage`, `paired_daily_diff`, `stationary_bootstrap_mean` |
| `evaluate.py` | `RunSpec`, `run_baselines`: the Phase 4 runner |
| `gates.py` | `check_all`: programmatic entry gates |

### `marketpulse.serving` and `marketpulse.api` (Phase 8a)

| Module | Purpose |
|---|---|
| `serving/build.py` | `build_store` |
| `serving/store.py` | `ServingStore` (lazy Parquet scans, `check_date`, `clamp`); errors `NotFound`, `BeyondVisible`, `ServingError` |
| `serving/queries.py` | Read-only queries (§11.3) |
| `serving/replay.py` | `inputs_at`, `outcome_after` |
| `serving/status.py` | `card_status`, `log_to_pct`, `prob_to_pct` |
| `api/app.py` | `create_app(store_path, display)` FastAPI factory |
| `api/schemas.py` | `Envelope`, `ErrorBody` |

## 16. Configuration reference

Configs are versioned: changing a value means a **new version file** plus a decision-log entry, because config hashes are recorded in every lineage.

| File | Status | Controls |
|---|---|---|
| `configs/targets/target_contract_v1.yaml` | ACCEPTED for Phase 3 code (cutoff PROVISIONAL) | Calendar, cutoff, price basis, target formulas, thresholds (k = 227 primary; sensitivity variants) |
| `configs/features/market_v1.yaml` | PROPOSED | Windows (5/20/60/252), return horizons, rolling statistics, volume handling |
| `configs/news_availability/v1.yaml` | PROPOSED | Availability classes, inclusive boundary, windows 1/5/20, blocked sentiment and embeddings, dedup rules |
| `configs/splits/split_v1.yaml` | FROZEN | Partition boundaries, embargo, test-window rules |
| `configs/dataset_build/v1.yaml` | — | Which configs and Phase 2 inputs Phase 3 uses; families, views, news variants |
| `configs/phase2/fnspid_canonical_v1.yaml` | ACCEPTED | Snapshot, start date, segment rule, universe rules, seam dates, news class map, coverage |
| `configs/baselines/baselines_v1.yaml` | ACCEPTED | C0–C4, E0–E1 definitions, schedule, metrics, bootstrap, δ |
| `configs/dashboard/v1.yaml` | (D-047, D-048) | Inputs, store root, served models, `visible_until`, display windows, ports, caveats |
| `configs/forecast.yaml`, `configs/universe.yaml` | **Frozen** Phase 0 pilot | Track P history. Never edit. |

## 17. Command-line reference

All commands run from the repository root with `.venv\Scripts\python`. **Warning:** several scripts take no arguments and run immediately; they do **not** understand `--help` (§21).

### 17.1 Phase 1 (`scripts/phase1/`)

| Script | Does | Network? |
|---|---|---|
| `download_fnspid.py [--only PATH …]` | Download FNSPID at the pinned revision, verify SHA-256, make files read-only | Yes (~29.6 GB) |
| `audit_fnspid_prices.py` | Stage prices from the zip; write price audit reports | No |
| `stage_fnspid_news.py <file>` | Stage one news CSV without bodies | No |
| `audit_fnspid_news.py` | Audit staged news | No |
| `verify_timestamp_sample.py <file> <host> <class> <n>` | Compare FNSPID dates with publisher pages | Yes |
| `reconcile_prices.py` | FNSPID vs Alpha Vantage IBM | Yes (public demo) |
| `provider_reachability.py` | DNS/TLS/HTTP probes, no keys | Yes |
| `massive_smoke_test.py` | Massive API smoke test; writes BLOCKED without `MARKETPULSE_MASSIVE_API_KEY` | Yes |
| `news_latency_poller.py --session --interval --until-local` | After-close first-observed news capture | Yes (key) |
| `check_determinism.py` | Rebuild staged outputs and compare bytes | No |

### 17.2 Phase 2 (`scripts/phase2/`)

| Script | Does |
|---|---|
| `sec_entity_types.py <tickers.txt>` | Fetch and cache SEC EDGAR entity types (≤ 4 requests/s, generic User-Agent) to `data/raw/sec/entity_types.json` |
| `build_canonical.py` | Build all Phase 2 tables and reports (about 30 s). **No arguments; runs on launch.** |

### 17.3 Phase 3: `scripts/phase3/mp3.py`

| Command | Does |
|---|---|
| `inspect-sources` | List Phase 1/2 prerequisites and whether they exist |
| `build [--fixture] [--out DIR] [--dataset-version V]` | Full build. Default out: `data/processed/phase3` (real) or `data/processed/fixture_build` (fixture). **The real build used `--dataset-version mp-dataset-v1-track-r`**; the default is `mp-dataset-v1`. |
| `build-labels`, `build-market-features`, `build-news-features`, `build-views` | Aliases of `build` that print one stage's outputs |
| `split-manifest --build DIR` | Print the split manifest |
| `quality-check --build DIR` | Verify build invariants |
| `leakage-test` | Run the Phase 3 unit and leakage suites |
| `rebuild --manifest DIR/lineage.json` | Rebuild from recorded inputs and compare hashes |

Also `real_leakage_check.py`: the real-data leakage audit (**no arguments; runs on launch**, about 1 minute).

### 17.4 Phase 4: `scripts/phase4/mp4.py`

| Command | Does |
|---|---|
| `precheck [--json PATH]` | Evaluate 14 entry gates (G01–G11, with G06 per decision); exit 3 if blocked |
| `run` | Real-data baselines into `reports/phase4/` (overwrites); refuses with exit 3 unless every critical gate passes |
| `run --fixture [--out DIR]` | Synthetic run into `data/processed/phase4_fixture`, stamped `SYNTHETIC - NOT PERFORMANCE EVIDENCE` |

### 17.5 Phase 8a (`scripts/phase8/`)

| Command | Does |
|---|---|
| `build_serving_store.py [--unlock-test]` | Build the store (about 20 s) and write `data/serving/CURRENT` |
| `run_dashboard.py [--config PATH] [--api-only]` | Start the API on 127.0.0.1:8765 and the UI on 127.0.0.1:8501 |

### 17.6 Exit codes (Phase 3, 4 and 8 CLIs)

| Code | Meaning |
|---|---|
| 0 | OK |
| 2 | Contract or config error |
| 3 | BLOCKED: prerequisites or gates missing, or an unlock refused |
| 4 | A check failed |

All `mp3.py` and `mp4.py` commands accept `--dry-run`.

## 18. Test suite reference

Run with `.venv\Scripts\python -m pytest`. **274 tests**, all passing on 2026-12-17 (about 36 s).

| File | Tests | Covers |
|---|---:|---|
| `unit/test_calendar.py` | 19 | Sessions, holidays, early closes, cutoffs across DST |
| `unit/test_timestamps.py` | 15 | FNSPID date parsing and classes |
| `unit/test_corporate_actions.py` | 11 | Splits, adjusted-close steps, seams |
| `unit/test_dedup.py` | 5 | Normalisation, near duplicates |
| `unit/test_ohlc.py` | 4 | Bar validity |
| `unit/test_providers.py` | 6 | Massive client redaction, latency store |
| `unit/test_phase2_canonical.py` | 8 | Segments, seams, jump rule, dividends, universe ranking and its point-in-time invariance, news mapping |
| `unit/test_phase3_labels.py` | 19 | Targets, thresholds (incl. SQL cross-check), events |
| `unit/test_phase3_market_features.py` | 8 | Feature windows, truncation invariance |
| `unit/test_phase3_news.py` | 14 | Availability classes, demotion, coverage states, lag rule |
| `unit/test_phase3_membership.py` | 2 | Membership-restricted samples |
| `unit/test_phase4_baselines.py` | 12 | C0–C4, E0–E1 |
| `unit/test_phase4_metrics.py` | 7 | Metric implementations |
| `unit/test_serving.py` | 27 | Store build filter, status, units, queries, defence on a leaky store |
| `integration/test_phase3_pipeline.py` | 11 | End-to-end Phase 3 fixture build, determinism |
| `integration/test_phase4_fixture_run.py` | 6 | End-to-end Phase 4 fixture run, stamping, gating |
| `integration/test_api.py` | 57 | Every endpoint on clean and leaky stores, status codes, unlock refusal |
| `integration/test_streamlit_app.py` | 15 | Every page, cards, Unavailable/Degraded display, replay toggle, watchlist |
| `leakage/test_phase3_end_to_end_leakage.py` | 7 | Truncated and poisoned inputs give identical features |
| `leakage/test_phase4_chronology.py` | 8 | Fits use only train rows; changing test-period data leaves fitted parameters and earlier forecasts unchanged; the target is never a predictor |
| `leakage/test_phase4_truncation.py` | 13 | Predictions unchanged when future data is removed |

All tests use synthetic fixtures; none reads the real data. The real-data checks are separate scripts (`real_leakage_check.py`, `mp4.py precheck`).

---

# Part IV: Operating it

## 19. Setup

### 19.1 Environment

Windows with Python 3.11 is the tested platform.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install polars pyarrow pandas exchange_calendars pyyaml numpy pytest
# dashboard (D-047)
.venv\Scripts\python -m pip install "streamlit>=1.40" "fastapi>=0.110" "uvicorn>=0.30" "httpx>=0.27"
.venv\Scripts\python -m pytest
```

There is no build backend in `pyproject.toml`, so install dependencies directly as above rather than with `pip install -e .`. Scripts add `src/` to `sys.path` themselves, and pytest uses `pythonpath = ["src"]`. For ad-hoc Python, set `PYTHONPATH=src`.

### 19.2 Environment variables

| Variable | Used by | Default |
|---|---|---|
| `MARKETPULSE_MASSIVE_API_KEY` | Phase 1 Massive scripts | unset (scripts report BLOCKED) |
| `MARKETPULSE_SERVING_ROOT` | API | `data/serving` |
| `MARKETPULSE_DASHBOARD_CONFIG` | API display settings | unset |
| `MARKETPULSE_API_URL` | Streamlit client | `http://127.0.0.1:8765` |
| `MARKETPULSE_WATCHLIST_PATH` | Watchlist page | `data/dashboard/watchlist.json` |

Never put keys or secrets in files.

### 19.3 Data you need

| To do this | You need |
|---|---|
| Run the tests | Nothing; tests use synthetic fixtures |
| Use the dashboard | `data/serving/` (or Phase 3 build + Phase 4 run + curated tables to build it) |
| Rerun Phase 4 | `data/processed/phase3/` |
| Rerun Phase 3 | `data/curated/` |
| Rerun Phase 2 | `data/staged/` + `data/raw/sec/entity_types.json` |
| Start from nothing | Network access to download FNSPID (~29.6 GB) |

## 20. Runbooks

### 20.1 Run the dashboard

```powershell
.venv\Scripts\python scripts/phase8/build_serving_store.py   # only if data/serving/CURRENT is missing or inputs changed
.venv\Scripts\python scripts/phase8/run_dashboard.py
```

Open <http://127.0.0.1:8501>. Pick an origin date (up to 2021-12-30) and a security in the sidebar. Good first checks: AAPL on 2019-06-14; NVDA for news (2011–2021 coverage). Stop with **Ctrl+C** in the launcher's terminal, which stops both servers.

Query the API directly:

```powershell
curl http://127.0.0.1:8765/api/v1/system/health
curl "http://127.0.0.1:8765/api/v1/forecast/AAPL%230?origin=2019-06-14"
curl "http://127.0.0.1:8765/api/v1/news/NVDA%230?origin=2021-03-01&window=10"
```

Interactive API docs (generated by FastAPI) are at <http://127.0.0.1:8765/docs>.

### 20.2 Run the tests

```powershell
.venv\Scripts\python -m pytest                       # everything
.venv\Scripts\python -m pytest tests/leakage         # leakage suites only
.venv\Scripts\python scripts/phase3/mp3.py leakage-test
```

### 20.3 Try the pipeline on synthetic data

```powershell
.venv\Scripts\python scripts/phase3/mp3.py build --fixture        # → data/processed/fixture_build
.venv\Scripts\python scripts/phase3/mp3.py quality-check --build data/processed/fixture_build
.venv\Scripts\python scripts/phase3/mp3.py rebuild --manifest data/processed/fixture_build/lineage.json
.venv\Scripts\python scripts/phase4/mp4.py run --fixture          # → data/processed/phase4_fixture
```

Fixture outputs are stamped SYNTHETIC and are never performance evidence.

### 20.4 Full real-data rebuild

Order matters; each step consumes the previous one's output.

```powershell
.venv\Scripts\python -I scripts/phase2/build_canonical.py                                   # data/curated/
.venv\Scripts\python scripts/phase3/mp3.py build --dataset-version mp-dataset-v1-track-r     # data/processed/phase3/
.venv\Scripts\python -I scripts/phase3/real_leakage_check.py                                # reports/phase3/
.venv\Scripts\python scripts/phase4/mp4.py precheck --json reports/phase4/precheck.json     # must say READY
.venv\Scripts\python scripts/phase4/mp4.py run                                              # reports/phase4/ (overwrites)
.venv\Scripts\python scripts/phase8/build_serving_store.py                                  # data/serving/
```

Then compare the new content hashes with those in §12.3.

- Identical data gives identical table hashes. The manifest's `code_version`, however, changes whenever code under `src/` changes, so the overall content SHA-256 will differ after code changes even when the data does not. Compare `output_logical_hashes` and row counts to confirm the data is the same.
- These steps rewrite tracked files under `reports/`. Commit first, so that the Phase 4 run records `dirty: false`, and review `git diff reports/` afterwards.

### 20.5 Inspect outputs

```python
import polars as pl
labels = pl.read_parquet("data/processed/phase3/labels/samples_labels.parquet")
preds  = pl.read_parquet("reports/phase4/predictions/RANGE_CONT.parquet")
print(pl.read_csv("reports/phase4/baseline_metrics_continuous.csv")
        .filter(pl.col("partition") == "validation").select("task", "model", "mae_pooled"))
```

Do **not** compute statistics on test-partition labels (`partition == "test"`) outside the pre-registered Phase 5 unlock. That rule exists to keep the test window honest.

### 20.6 Adopt D-014v2 (if the owner accepts it)

The universe changes, so everything downstream must be rebuilt: Phase 2 (new universe id), Phase 3, the real leakage check, Phase 4 precheck and run, then a new serving store. Report v1 and v2 results side by side; v1 results stay published.

### 20.7 Unlock the dashboard test window (after Phase 5)

Only after `mp5.py evaluate --unlock-test` has written its entry to `reports/phase5/test_access_log.jsonl`:

```powershell
.venv\Scripts\python scripts/phase8/build_serving_store.py --unlock-test
```

## 21. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| A script ran a full build when you passed `--help` | `build_canonical.py`, `real_leakage_check.py` and most Phase 1 scripts take no options and run immediately. Read the docstring instead (§17). |
| `ModuleNotFoundError: marketpulse` | Run from the repository root and set `PYTHONPATH=src` for ad-hoc Python. Scripts and pytest set it themselves. |
| A DLL load is refused | Windows Application Control. Do not work around it; record the blocked module and choose an alternative (that is why DuckDB is not used). |
| `UnicodeEncodeError: 'charmap'` when printing | The cp1252 console. Set `PYTHONIOENCODING=utf-8`. |
| API returns 404 for a valid ticker | `#` must be `%23` (`AAPL%230`); or the date is not a session (weekend, holiday); or the stock was not a universe member that year. |
| API returns 409 | The date is after 2021-12-30 (D-048). Intended. |
| Dashboard says "API not reachable" | Start the API (`run_dashboard.py`, or `--api-only`), or point `MARKETPULSE_API_URL` at it. |
| API fails with "no CURRENT pointer" | Run `build_serving_store.py`. |
| Empty news panel | FNSPID news is sparse and uneven by ticker and year. That is not evidence of no news. |
| `mp4.py run` exits 3 | A gate failed. Run `mp4.py precheck` and read the failing check. |
| `scripts/check_phase0.py` or `validate_skills.py` fails | Expected: `docs/phase-0/` is missing (D-002). |

## 22. Rules for changing things

- **Targets, thresholds, cutoff, features, splits, baselines:** new versioned config file plus a decision-log entry; never edit an ACCEPTED config in place.
- **Never edit** `configs/forecast.yaml` or `configs/universe.yaml`.
- **Never weaken** a point-in-time control: an availability rule, window boundary, train-only fit, test-window exclusion, or any of the dashboard's three guards.
- **New dependency:** a decision-log entry stating its purpose, and an import test under Windows Application Control.
- **New data source:** licence review first (Phase 1 style). Record capabilities only with evidence and an access date.
- **Every exclusion** gets a reason code and appears in a count.
- **Every reported number** cites a manifest or source.
- **Decisions:** never turn an UNRESOLVED decision into a code default.

---

# Part V: Status

## 23. Results so far

All numbers are real-data results on universe v1, from [PHASE_4_GATE_DECISION.md](PHASE_4_GATE_DECISION.md) (run `475cdeed…`). Lower is better.

**Intraday range, MAE (log units):**

| Model | Validation | Test | Test vs C0 |
|---|---:|---:|---|
| C0 persistence | 0.01014 | 0.01174 | reference |
| C3 EWMA-5 | **0.00878** | 0.00963 | −18.0%, better |
| C4 HAR-inspired | 0.00886 | **0.00913** | −22.3%, better |

**Overnight gap, MAE:**

| Model | Validation | Test | Test vs C0 |
|---|---:|---:|---|
| C0 persistence | 0.00890 | 0.00841 | reference |
| C2 median-20 | **0.00686** | 0.00607 | −27.9%, better |
| C2 median-60 | 0.00718 | **0.00599** | −28.8%, better |

**Events, Brier (test):** range E1 0.0852 vs E0-smoothed 0.0973 (12.6% better); gap E1 0.0934 vs 0.0958 (2.7% better, not shown to exceed δ = 2%). E1 test ROC-AUC: range 0.763, gap 0.636.

**What this means:** simple adaptive baselines beat "same as yesterday" by roughly 18–29%. Range is more predictable than gap. The validation-best models are the comparison targets for Phase 5. No result yet says anything about news.

### 23.1 Final results, Phases 5–7 (universe v2, test 2022–2023)

Full tables and sources: [FINAL_REPORT.md](FINAL_REPORT.md).

| Question | Result |
|---|---|
| ML vs strongest validation-chosen baseline | Range size +3.6%, gap size +3.0%, gap event +3.8% (all improvements); range event −1.8% (inconclusive). The ML model is 1.9% worse than C4 on range size. |
| News (date-only, lagged) on top of market data | No value: P2–P4 equivalent within ±2%; P1 (range size) −0.26%. Verified-time news is not testable. |
| Calibration (H4, H5) | Both null after Holm. Static Platt helps range events and hurts gap events. ACI q90 coverage is 0.902 / 0.904. |

## 24. Limitations

1. **Survivorship bias.** The v1 universe excludes companies no longer in today's EDGAR map. Results describe large, liquid US operating companies that still file with the SEC, not the whole historical market.
2. **The 2020 truncation.** Many FNSPID price files stop in 2020, which shrinks the post-2020 candidate pool. For example, GOOGL's history ends on 2020-04-01.
3. **Unverified bar finalisation and cutoff.** No source timestamps; the 20:00 ET cutoff is PROVISIONAL.
4. **Open-price convention unverified** (D-034).
5. **News is date-only and sparse.** Crawl completeness is assumed, and the source mix changes in mid-2020.
6. **Validation contains the COVID shock**, so CIs are wide and rankings differ between validation and test.
7. **Pooled models** ignore issue heterogeneity; C4's gap ε is degenerate (review §4).
8. **Static fits** are 3–5 years old by the test period, which favours adaptive baselines.
9. **No live mode.** D-022 is UNRESOLVED.
10. **Licences** allow owner-only, non-commercial use: no public dashboard, no article bodies.

## 25. Open decisions and next steps

D-014v2, D-046 and the Phase 5–7 specifications were accepted by delegation, and the clean Phase 4 rerun is done. The research programme is complete, and the test window is spent.

| Item | Owner action |
|---|---|
| D-003 cutoff, D-022 live providers, D-035 Massive training | Need provider credentials, latency measurements and written licence answers |
| D-002 Phase 0 documents | Recover or formally retire `docs/phase-0/` |
| New experiments (`*_v2`) | Verified-time news, content features, C4 as the range reference, a survivorship-free universe; each needs unseen data ([FINAL_REPORT.md](FINAL_REPORT.md) §10) |
| Optional product work | Phase 8 full dashboard (the test window may now be shown) and Phase 9 local Docker |

## 26. Known stale statements in other documents

These were accurate when written and have since been overtaken. They are listed so they do not mislead.

| Where | Says | Now |
|---|---|---|
| D-001 in the decision log | "Initialise version control: PROPOSED (urgent)" | Git is initialised; the repository has commits |
| Phase 1 decision log, exit evidence item 5 | Repository not under version control | Same as above |
| D-036 "Finding" | NVDA, UNH and BRK-B are absent | NVDA is present (`NVDA#0`, 2008-01-02 to 2023-12-28, file `nvda.csv`). UNH and BRK-B are not in the v1 universe; whether FNSPID lacks them was not re-checked here. |
| `mp3.py` help text | Real builds exit 3 until Phase 2 exists | Phase 2 outputs exist; real builds run |
| `configs/dataset_build/v1.yaml` | `status: CODE_READY_INPUTS_BLOCKED`; "none exist" | Inputs exist. The file is not edited because its hash is part of the Phase 3 lineage. |
| PHASE_3_DATA_DICTIONARY.md §1 | `partition` is `test` or `unassigned_unfrozen` | All four partitions are assigned (split FINAL) |
| PHASE_3_LEAKAGE_AUDIT.md | Fixture-only; 117 tests | Real-data audit results are in the Phase 3 gate (§12.2); the suite now has 274 tests |
| `src/marketpulse/__init__.py` docstring | "Phase 1 contains only data-feasibility audit code" | The package spans Phases 1–4 and 8a |
| MarketPulse_Project_Guide.md | Original roadmap (its Phase 4 = news, Phase 6 = interface) | Superseded by the phase plan in §1.3 |
