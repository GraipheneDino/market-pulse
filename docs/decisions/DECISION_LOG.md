# MarketPulse v2 decision log

**Started:** 2026-12-16. The Phase 0 decision log (`docs/phase-0/DECISION_LOG.md`, 30 entries) is missing from the workspace. If it is recovered, its entries keep their original IDs and the cross-references below are updated.

**Status values:** ACCEPTED · PROPOSED · PROVISIONAL · UNRESOLVED (see the [planning README](../planning/README.md)). **Owner** is the project owner unless stated. An entry becomes ACCEPTED only when the owner records the date and their acceptance here.

**Entry format** (from [CONTEXT.md](../../CONTEXT.md)): ID · Topic · Status · Decision · Rationale · Evidence · Alternatives · Consequences · Validation test · Blocks.

---

### D-000 · Precedence between PRD v2.0 and the Phase 0 pilot
- **Status:** ACCEPTED 2026-12-16 (decided by Claude Code on the owner's explicit delegation: "Make the pending decisions"). The proposed decision below is adopted unchanged. Track P re-versioning is deferred until a current-data provider exists.
- **Proposed decision:**
  - PRD v2.0 governs.
  - The Phase 0 pilot is preserved as **Track P**, a prospective CAT/KO forward test. Its contract is re-versioned to the v2 target, cutoff and threshold definitions **before its first data collection**. The existing `configs/forecast.yaml` and `configs/universe.yaml` stay byte-frozen as history.
  - Track R (historical, FNSPID era) is the primary research track.
- **Rationale:** The user designated the PRD as primary. The pilot has zero collected snapshots, so re-versioning costs no evidence. Its 2027 reserved dates are the only genuinely future test data the project has.
- **Evidence:** [Audit §2](../planning/01_PRD_AUDIT.md). Phase 0 review: zero qualifying snapshots.
- **Alternatives:**
  - (a) Keep the pilot's 18:00 cutoff, `(H−L)/L` target and 60-session rule, and amend the PRD.
  - (b) Run two contracts in parallel. Rejected: K-08.
- **Consequences:** D-003, D-004 and D-007 apply to both tracks.
- **Validation:** One contract file referenced by both tracks, with its hash in every run manifest.

### D-001 · Initialise version control
- **Status:** ACCEPTED, done. Git history exists (first commit `f354bdb`, 2026-12-16) with a private remote `origin`. Status corrected 2026-12-20.
- **Decision:** Run `git init`. The first commit holds the existing files plus this planning pack. Add a private remote.
- **Rationale:** The Phase 0 docs were lost with no history (R-01, R-03).
- **Validation:** `git log` shows the baseline commit. The existing `.gitignore` excludes data and secrets (verified by reading it).

### D-002 · Recovery of the missing Phase 0 documents
- **Status:** UNRESOLVED
- **Decision needed:** Can the owner recover `docs/phase-0/*`, `docs/DATA_SOURCE_AUDIT.md`, `docs/forecast-output.schema.json`, `docs/SKILL_ROUTING_TESTS.md` and `MarketPulse_Phase_Checklist_and_Assurance_Plan.md`, for example from another machine, a backup or the Codex workspace?
- **If they are not recoverable:** Mark the 29 Nov review's evidence as no longer reproducible. Update the README links and the two validators.
- **Validation:** `python -B scripts/check_phase0.py` passes again, or is formally retired.

### D-003 · Forecast cutoff
- **Status:** PROVISIONAL
- **Decision:**
  - 20:00:00 America/New_York on each XNYS origin session, early closes included.
  - Availability is inclusive at full timestamp precision (`available_at_utc ≤ cutoff_utc`).
  - Inputs not final by the cutoff make the forecast Degraded or Unavailable per the status rules.
  - If the bound target session is not held, the forecast is withdrawn (Phase 0 policy inherited).
- **Rationale:** PRD §5.1. Inclusive boundary kept from Phase 0.
- **Evidence still needed:** Provider delivery times (P-2). NYSE Daily TAQ is typically 20:30 ET, after this cutoff.
- **Alternatives:** 18:00 ET (Phase 0); a pre-market refresh as a separate product (PRD §5.3).
- **Validation:** DST and boundary tests (research plan §11).
- **Revisit at:** Phase 1 exit.

### D-004 · Range target
- **Status:** PROPOSED (formula **REQ** PRD §4.1)
- **Decision:**
  - `R = ln(H/L)`, natural log, on regular-session H and L in USD.
  - Metrics on the log scale. Display as `100(e^R − 1)` %.
  - Null if H or L is missing or invalid.
- **Open:** whether a given source's H and L are regular-session only (F-06).

### D-005 · Gap target
- **Status:** PROPOSED (formula **REQ** PRD §4.2)
- **Decision:**
  - `G = |ln(O_{t+1}/C_t)|`, where `C_t` is the close of the previous valid session.
  - No normalisation by elapsed time. `hours_since_prev_close` is a feature and a reporting stratum.
  - Null if the previous session is not the immediately preceding XNYS session for the issue (halt or suspension).

### D-006 · Price adjustment basis
- **Status:** PROPOSED
- **Decision:**
  - Range is computed on same-day raw H and L, so the ratio is invariant to any adjustment factor.
  - Gap uses **split-adjusted, dividend-unadjusted** prices: the dividend drop is a real price move users experience.
  - `is_ex_dividend_date` and `dividend_yield_on_ex` are features, because ex-dates are announced in advance. Verify the announcement timing per source.
  - Sensitivity analysis with total-return adjustment.
  - Price-level filters use **unadjusted as-of** prices only (F-07).
- **Alternatives:** Fully adjusted (hides real gaps); fully raw (split artefacts).
- **Validation:** Split fixtures; a known CAT dividend ex-date (cited in the Phase 0 review).

### D-007 · Event threshold estimator
- **Status:** ACCEPTED 2026-12-16 by the project owner (order statistic primary; the Phase 3 spec's linear default is the sensitivity variant `p90_linear_type7`). Rule **REQ** PRD §4.4.
- **Decision:**
  - Q = the 227th smallest (k = ⌈0.9·252⌉) of the 252 most recent valid observations ≤ origin *t*.
  - Event = strict exceedance. Ties → 0. Fewer than 252 valid observations → null label.
  - The P95 threshold (k = 240) and the Phase 0 60-session rule (54th of 60) are pre-declared sensitivity analyses.
- **Validation:** Python and SQL independent implementations agree on 100% of fixture and real rows.

### D-008 · Valid session observation
- **Status:** PROPOSED
- **Decision:** A session is valid when:
  - It is an XNYS session.
  - O, H, L and C are all present and > 0.
  - OHLC is consistent.
  - Volume > 0.
  - It is not a stale repeat.
  - It is not quarantined by validation.
- Early-close sessions are valid but carry `is_early_close`.
- `H == L` with volume > 0 is valid, giving R = 0.

### D-009 · Minimum history
- **Status:** PROPOSED
- **Decision:** 252 valid sessions before the first eligible origin, for all tasks (one shared sample). Feature min-periods = window length.
- **Consequence:** Newly listed issues enter about one year after listing.

### D-010 · Issue identity
- **Status:** PROPOSED
- **Decision:** `issue_id` primary key, with `issue_symbol_history` (valid_from, valid_to, known_at). Inherited from the Phase 0 roster convention.

### D-011 · Trading calendar
- **Status:** PROPOSED
- **Decision:** Use `exchange_calendars` XNYS (a new dependency; purpose: session and early-close truth). Validate it against the fixtures in research plan §11.5 before use.
- **Alternatives:** `pandas_market_calendars`; a hand-maintained table.

### D-012 · Timestamp classification rules
- **Status:** PROPOSED
- **Decision:** Rules in [data plan §A.5](../planning/04_DATA_FEASIBILITY_PLAN.md). Values to fix: per-stratum sample size of 100, tolerance of 15 min, upper bound of 2%, buffer at the 99th percentile of lag.
- **Validation:** Rules versioned in `configs/timestamp_rules/`. Class counts reproducible.

### D-013 · Class B lag policy
- **Status:** PROPOSED
- **Decision:** `available_at = D 23:59:59.999999 America/New_York`, so the first use is at the next trading session's cutoff. Increase the lag if N11 shows date shifts.

### D-014 · Research universe
- **Status:** ACCEPTED 2026-12-16 (by delegation). Universe `mp-universe-liquid200-v1`:
  - **Rule:** For each calendar year Y from 2010 to 2023, membership = the **top 200** issues ranked by **median daily dollar volume (close × volume)** over the issue's last 252 valid sessions before the first XNYS session of Y.
  - **History requirement:** at least 252 valid sessions by that date.
  - **Membership period:** every origin in year Y.
  - **Why dollar volume:** it is invariant to split back-adjustment (price/k × volume·k), so the ranking uses only data available at the ranking date (F-07).
  - **Why 200:** a large-cap, liquid cross-section that fits the 3.5 GB of free RAM on the workstation. The size was chosen for compute reasons before any target statistic was seen.
  - **Not selected on news availability.**
  - **Amendments added during the Phase 2 build (2026-12-16), each prompted by an observed defect and fixed before any target statistic was computed:**
    - **Equity filter:** the ticker must map in SEC EDGAR's *current* `company_tickers.json` to `entityType == operating` with an SIC code, and that SIC must not be 6221. Without it the top 200 contained ETFs, leveraged ETFs and commodity trusts (SPY, QQQ, TQQQ, FAS, GLD, UVXY, …).
    - **Recency:** the last valid bar must fall within 10 calendar days before the rank date. Truncated files such as FB (ends 2020-07-02) were being ranked into 2022.
    - **Plausibility:** median dollar volume must be ≤ $100B/day. The FNSPID "FTAI" series is index-like, with about $330B/day in 2009.
    - **Upper-case tickers:** 259 archive files have lower-case names, e.g. `nvda.csv`.
  - **Limitations:**
    - No point-in-time index-membership source exists. The candidate set is FNSPID's file list.
    - **The EDGAR filter adds survivorship bias.** Companies acquired, renamed or delisted before 2026 are absent from EDGAR's current list and are excluded: 179 tickers above some year's cut-off are not in EDGAR, including ATVI, AGN, ALXN, ANTM, CTXS, FB and HES, alongside ETFs. See `reports/phase2/universe_exclusions_above_cutoff.csv`.
    - From 2021, candidates are only tickers whose files extend past 2020.
- **Original proposed approach (superseded):** Issues with point-in-time S&P 500 membership at the origin date, if a dated membership source is obtainable. Otherwise, all FNSPID issues meeting a point-in-time liquidity rule (unadjusted as-of price ≥ $5 and 20-session median dollar volume ≥ X, both computed from past data), with a documented survivorship limitation. The universe is not selected on news availability.

### D-015 · Partition dates
- **Status:** ACCEPTED 2026-12-16. The test window was accepted by the owner. The remaining boundaries were decided by delegation. All are by **target session**:
  - **train:** 2010-01-04 to 2018-12-28
  - **validation:** 2019-01-02 to 2020-06-29
  - **calibration:** 2020-07-01 to 2021-12-30
  - **test:** 2022-01-03 to 2023-12-28
  - Embargo: one unassigned session between consecutive partitions (2018-12-31, 2020-06-30, 2021-12-31).
- **Notes:**
  - Chosen without looking at any target statistic.
  - The FNSPID price vintage seams (2020-04/06/07) fall inside validation and are voided by D-033.
  - The news-source break (nasdaq.com only from 2020-06-11) falls at the validation/calibration boundary.
- **Rule:** label statistics may be reported only for target sessions outside the test window until the pre-registered unlock.
- **Procedure for the remaining boundaries:** [Research plan §3](../planning/05_RESEARCH_IMPLEMENTATION_PLAN.md).

### D-016 · Primary metrics, tests and power threshold
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation"), amended as below. Implemented in `marketpulse.evaluation.inference`.
- **Accepted procedure:** per-date loss differential (issues averaged first); Diebold–Mariano with a Newey–West (Bartlett) HAC variance, lag `floor(4·(n/100)^(2/9))`, Harvey–Leybourne–Newbold correction, Student t with n − 1 df; stationary block bootstrap 95% CI (mean block 20, 1,000 draws, seed 20261216); Holm across the four primary comparisons at α = 0.05; TOST at δ (D-017) only where D-046 says equivalence is attainable.
- **Amendment:** the "minimum Class A count by power calculation" is moot. No Class A news exists in FNSPID (D-039), so the precision rule D-046 (validation CI half-width against δ) takes its place.
- **Decision:**
  - P1–P4 as defined in [research plan §7](../planning/05_RESEARCH_IMPLEMENTATION_PLAN.md).
  - DM-HAC on per-date differentials, block bootstrap, Holm correction at α = 0.05.
  - The minimum Class A (issue, origin) count per partition is set by a power calculation run before unlock.

### D-017 · Equivalence margin δ
- **Status:** ACCEPTED 2026-12-16 (by delegation): **δ = 2% relative reduction in the primary loss** (MAE for continuous targets, Brier for events), compared against the reference model on common rows.
- **Rationale:** A smaller difference is not material for a next-session risk indicator. 5% would make "equivalent" too easy to declare. Fixed before any real result exists.
- **Decision needed:** The smallest relative loss reduction that would matter to a user, e.g. 1%, 2% or 5%. Must be set before test unlock. Rationale: Takham et al. (2026).

### D-018 · Modelling unit
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation"). One pooled panel model per task (M1, M2). `security_id` is never a feature. Issue-relative information enters only through origin-time features (ratios to the issue's own threshold, volume z-scores). Per-issue models were not run.
- **Decision:** Pooled panel models per task with issue-relative features. Per-issue models exploratory only.

### D-019 · Data stack
- **Status:** PROPOSED
- **Decision:** pandas + DuckDB + Parquet (pyarrow). No Polars. No PostgreSQL until Mode B needs it.
- **Rationale:** Compatibility with sklearn, statsmodels and pandera; DuckDB handles the 29.6 GB out of core.

### D-020 · Experiment tracking and registry
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation"), **amended: no MLflow.** JSON run manifests are kept from Phase 2 onward. Each manifest records the git revision (captured before outputs are written), `code_version`, config, split and pre-registration hashes, input lineage hashes and output logical hashes. MLflow is not installed, would add a large dependency tree plus a store, and adds no lineage the manifests lack. Model artefacts are reproducible by deterministic refit; predictions are persisted with logical hashes.
- **Decision:** JSON run manifests from Phase 2. MLflow (SQLite backend) from Phase 4.

### D-021 · UI and API
- **Status:** ACCEPTED 2026-12-17 by the project owner ("FastAPI first").
- **Decision:** Streamlit consumes a read-only FastAPI over HTTP. The UI never touches storage directly. Both are bound to 127.0.0.1 (owner-only use; licences forbid public display, D-025).

### D-022 · Operational providers
- **Status:** UNRESOLVED (**blocks Mode B**)
- **Procedure:** [Data plan Part B](../planning/04_DATA_FEASIBILITY_PLAN.md).

### D-023 · Sentiment model
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation") as a protocol, but **INFEASIBLE in this environment. Sentiment (N2) is skipped** (owner instruction: "If FinBERT's licence or import fails, record sentiment as infeasible and skip it").
- **Licence check (2026-12-20, huggingface.co/ProsusAI/finbert, API sha `0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031`):** the weights are **CC BY-NC-SA 4.0** (non-commercial; adaptations share-alike); the code repository is Apache-2.0. Inference-only scoring for this non-commercial, owner-only research would be compatible, with attribution. Whether the owner's use is non-commercial is the owner's call (to-do J2).
- **Import gate (2026-12-20, `.venv`):** `torch 2.16.0+cpu` → `ImportError: DLL load failed while importing _C: An Application Control policy has blocked this file.` No workaround was attempted: no system interpreter, no alternative runtime, no third-party export. The torch/transformers stack was uninstalled (D-050). N3 (embeddings) is not applicable because it was conditional on N2.
- **Decision:** A FinBERT-family checkpoint pinned by revision hash. Headline-level scoring, deduplicated before inference.
- **Open:** compute benchmark (K-16), training-corpus dates (U-10).

### D-024 · Output coherence
- **Status:** UNRESOLVED
- **Options:**
  - (a) Show both outputs as produced, with a documented disagreement note.
  - (b) Repair crossing by row-wise sorting. Show the event probability unchanged.
  - (c) Derive the event probability from the quantile model.
- **PROPOSED:** (b), and log the crossing rate.
- **Status update:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation"): option **(b)**. Where q90 < q50 for a row, both are sorted row-wise (q90 := max, q50 := min). The crossing rate is logged per task in the serving-store manifest. The event probability comes from a separate model and is shown unchanged; disagreement with the quantiles is possible and is documented on the dashboard.

### D-025 · FNSPID licence interpretation
- **Status:** ACCEPTED 2026-12-17 by the project owner (dashboard plan approval)
- **Decision:** CC BY-NC 4.0 (most restrictive stated). Non-commercial only. No article bodies displayed. Attribution.

### D-026 · Benchmark and sector context sources
- **Status:** UNRESOLVED

### D-027 · Regime definition
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation"), **amended to a benchmark-free proxy** because D-026 (benchmark source) stays UNRESOLVED.
- **Decision:** the regime variable for origin *t* is the cross-sectional median, over that date's universe rows, of each issue's trailing-20 mean ln(H/L) (`range_log_mean_20`, known at cutoff *t*). Tercile cut-points are computed over train-partition dates only and frozen. The H4 contrast is high against the other two terciles. Implemented in `marketpulse.evaluation.regimes`.

### D-028 · Calibration protocol
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation"). Static Platt and isotonic calibrators are fitted only on the calibration partition (2020-07-01 to 2021-12-30) using the frozen models' predictions. The online variant (H5) refits Platt every 21 origin sessions on calibration rows plus evaluation rows whose target session is at most the origin. q90 uses ACI (γ = 0.005, a 252-session score window, calibration scores first). Expected events in the calibration slice: about 69,000 rows × about 0.13 prevalence, well above 200 per task.
- **Decision:** Static calibrators are fitted only on the calibration slice. Adaptive variants (H5) are strictly online, using outcomes of sessions earlier than each origin. Slice length is chosen so that expected events ≥ 200 per task (count from prevalence × rows, PROPOSED).

### D-029 · Prediction record schema
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation"). Schema **1.0.0** is the serving-store forecast record built from architecture §4.15:
  - identity: security, origin session, target session, task;
  - model and version;
  - value (q50 / q90 / event probability);
  - status and reason codes;
  - cutoff UTC;
  - input manifest hashes (in the store manifest);
  - news usage (`used_in_forecast`).

  Mode B fields (`generated_at_utc` before the next open, hash chain) stay unimplemented while Mode B is blocked (D-022).
- **Decision:** Fields in [architecture §4.15](../planning/02_ARCHITECTURE.md). Starts at schema 1.0.0 (the lost Phase 0 schema 0.1.0 cannot be extended).

### D-030 · Near-duplicate threshold
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation"): **near-duplicate detection is not applied.** No hand-labelled pairs exist, and a threshold set without them would be an invented default. Duplicates collapse only by exact `dup_group_id` (SHA-1 of the normalised URL, else of the normalised title; `news.availability`). Count features use duplicate groups. Syndicated near-duplicates may inflate counts; reported as a limitation.
- **Procedure:** Set on at least 300 hand-labelled pairs, reporting precision and recall.

### D-031 · Lockfile tool
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation"), **amended:** `requirements-lock.txt` from `pip freeze` of `.venv`, regenerated whenever the environment changes. Neither uv nor pip-tools is installed, and adding a tool only to lock is unnecessary.
- **Decision:** `uv`. Alternative: `pip-tools`.

### D-032 · Data versioning tool
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation"), as proposed.
- **Decision:** Content-addressed snapshots plus tracked JSON manifests. No DVC initially.

---

## Added by the Phase 1 data feasibility audit (2026-12-16)

Evidence for these entries is in `reports/`. See [DATA_SOURCE_DECISION_LOG.md](../../reports/DATA_SOURCE_DECISION_LOG.md).

### D-019 amendment · Query engine on the owner's workstation
- **Status:** PROPOSED
- **Finding:** DuckDB's native module is refused by Windows Application Control on this machine (`ImportError: DLL load failed … An Application Control policy has blocked this file`).
- **Decision:** Use Polars plus pyarrow plus Parquet for staging and audit. Re-test DuckDB only if the policy changes.
- **Evidence:** A full rebuild produced byte-identical Parquet (`reports/phase1/pipeline_determinism.json`).

### D-037 · PyYAML dependency
- **Status:** ACCEPTED (engineering)
- **Purpose:** Parse versioned YAML configs (`marketpulse.core.config`).
- **Note:** The C loader is unavailable on this workstation; the pure-Python `safe_load` is used.

### D-038 · Phase 3 executed as code + tests only
- **Status:** ACCEPTED 2026-12-16 by the project owner.
- **Decision:** Phase 3 modules are implemented and tested on synthetic fixtures. Real datasets stay BLOCKED until a Phase 2 gate exists.
- **Rationale:** No Phase 2 canonical inputs exist.

### D-039 · FNSPID news date semantics (Phase 1 verdict)
- **Status:** CONDITIONAL (Phase 1 gate, 2026-12-16)
- **Finding:** 98.56% of ticker-tagged records are date-only. The "UTC" label is mixed by stratum. Publisher verification is blocked (403).
- **Decision:**
  - Date-only records are eligible only at `cutoff(next XNYS session after D)`. This is provably safe for any timezone between −12 h and +14 h (`reports/NEWS_TIMESTAMP_AUDIT.md` §3).
  - Usable only as the separately labelled `date_only_lagged` family. Clock-time records are not promoted to a precise class.
  - Use `nasdaq_exteral_data.csv` only (it supersets `All_external.csv`).
- **Residual risk:** dates earlier than true publication; post-publication content edits.

### D-040 · Phase 4 baseline configuration
- **Status:** ACCEPTED 2026-12-16 (by delegation), unchanged from the proposal
- **Decision:** `configs/baselines/baselines_v1.yaml`:
  - C1 windows {5, 20, 60}; C2 windows {20, 60}; C3 spans {5, 20}.
  - C4: ε = 0.5 × min positive training y; median retransform primary, smearing variant.
  - E0: 252 prior labels, Beta(1, 9).
  - E1: C = 1 with 4 predeclared features.
  - Bootstrap: stationary block, mean 20, 1,000 draws.
- **Rule:** Nothing was chosen using data. Must be ACCEPTED before any real run.

### D-041 · Phase 4 rolling-origin / refit schedule
- **Status:** ACCEPTED 2026-12-16 (by delegation): **static**.
  - C4 and E1 are fitted once on the `train` partition. The same fits produce the validation and test forecasts.
  - Deterministic baselines (C0–C3, E0) update at each origin from their own past window.
  - No refit uses validation, calibration or test labels.
- **Supported alternative:** expanding refits every N sessions, using only target sessions before each block.

### D-042 · Logistic regression and metrics in NumPy
- **Status:** ACCEPTED (engineering)
- **Decision:** No scikit-learn dependency. Phase 4 uses its own IRLS logistic and metric implementations, verified against hand-computed cases.
- **Rationale:** scikit-learn is absent from `.venv`, and native DLLs can be blocked by Application Control on the workstation (as DuckDB was).

### Review of delegated decisions (2026-12-17)

See [DELEGATED_DECISIONS_REVIEW_2026-12-17.md](DELEGATED_DECISIONS_REVIEW_2026-12-17.md). Outcomes:

- D-014: amendment proposed (v2).
- D-017: kept; precision rule D-046 proposed.
- D-015, D-040, D-041: kept, with Phase 5 protocol additions.
- Others: kept.

### D-014v2 · Universe equity filter as a deny-list
- **Status:** ACCEPTED 2026-12-20 by delegation (owner: "Decide by delegation" and "Adopt v2, keep v1 reported"). Implemented as `configs/phase2/fnspid_canonical_v2.yaml` (`equity_filter: sec_deny_list`) and `marketpulse.phase2.canonical.sec_deny_list`. v2 outputs live in `data/curated_v2/`, `data/processed/phase3_v2/` and `reports/*_v2/`; v1 outputs and reports are kept unchanged and stay published.
- **Finding:** v1's "current EDGAR operating company" allow-list excluded about 61 operating companies that were renamed (BK→BNY, FI→FISV, MMC→MRSH, …), acquired or delisted. On 2010–2021 data those firms are riskier (median range +27%, median gap +24%, gaps > 10% +30%). v2 changes 9–28 of 200 slots per year.
- **Proposed rule:** Exclude a ticker only if it is in SEC's fund/ETF list (`company_tickers_mf.json`), is resolvable in EDGAR as non-operating or as SIC 6221, or is on a documented ETN list (TVIX, UGAZ). Otherwise presume an operating company. 413 issues.
- **If accepted:** rebuild Phase 2–4 as `mp-universe-liquid200-v2`. Keep the v1 results published and report both. v2 becomes primary for Phase 5+.

### D-046 · Precision rule for equivalence claims (complements D-017)
- **Status:** ACCEPTED 2026-12-20 by delegation, as proposed. Applied in the Phase 5 and Phase 6 pre-registrations.
- **Decision:** δ stays 2%. Before any test unlock that may claim equivalence, the pre-registration computes from **validation only** the expected 95% CI half-width of each primary relative loss difference. Where it exceeds δ, equivalence is declared unattainable and only the difference verdict is reported.
- **Evidence:** On train-period 500-date windows the CI half-width is about 1–2% for range, **9–10% for gap MAE** and about 0.1% for event Brier.

### D-047 · Dashboard dependencies
- **Status:** ACCEPTED 2026-12-17 (owner approved the Phase 8a plan)
- **Decision:** `streamlit` (UI, bundles altair for charts), `fastapi` + `uvicorn` (read-only API server, plain build without the optional native extras) and `httpx` (UI → API client; also used by FastAPI's test client). Installed as the `[dashboard]` optional group.
- **Gate evidence (2026-12-17, `.venv`):** pydantic_core 2.50.5, PIL 13.0.0, protobuf 7.37.0, pyarrow 26.0.1, altair 6.4.0, streamlit 1.68.0, fastapi 0.168.1, uvicorn 0.58.0 and httpx 0.29.0 all import. A Streamlit health check returned 200 and a FastAPI endpoint answered on 127.0.0.1. Nothing was blocked by Application Control.

### D-048 · Dashboard test-window visibility
- **Status:** ACCEPTED 2026-12-17 by the project owner
- **Decision:** The dashboard serving store and API expose **no data dated after 2021-12-30**: no bars, forecasts, outcomes or news. This keeps per-stock 2022–2023 outcomes out of view until the Phase 5 test unlock, so they cannot influence Phase 5 choices. Published Phase 4 aggregate metrics remain visible.
- **Enforcement:**
  - The builder filters at build time.
  - Every service-layer query also clamps.
  - The API returns 409 beyond the date.
  - Unlocking requires a rebuild with `--unlock-test`, which refuses (exit 3) unless `reports/phase5/test_access_log.jsonl` holds a JSON entry with `utc`, `revision` and `preregistration_sha256` (the fields PHASE_5_SPECIFICATION §9 requires). Each unlock is appended to `reports/phase8/unlock_log.jsonl`.
- **Scope note:** a forecast is dated by its origin. The forecast made at the last visible origin is shown even though its target session lies after the boundary; that target's outcome is withheld (409).

### D-043 · GARCH disposition
- **Status:** ACCEPTED 2026-12-16 (by delegation): **omitted** from Phase 4.
- **Rationale:** No validated mapping exists from conditional return variance to `ln(H/L)` or `|ln(O/C_prev)|`.
- **Revisit:** only with a specified, past-data-validated mapping, as an ancillary comparator.

### D-044 · Phase 2 rules for FNSPID canonical bars (adjustment verification, flags, coverage)
- **Status:** ACCEPTED 2026-12-16 (by delegation)
- **`adjustment_verified`:** true unless the row has an **unexplained split-like overnight jump** (`O_t/C_{t−1}` within 4% of a common split factor, `|ln| ≥ ln 1.2`). Conservative: it also blocks real crash days. A jump on a seam row counts as explained by the seam, so it voids only the gap (through `basis_break_before`), not the same-day range.
- **`basis_break_before`:** true on the first session after each D-033 seam date.
- **`split_event`:** false (no corporate-action feed).
- **`dividend_ex`:** inferred from steps in the `adj close / close` ratio, outside seams.
- **`source_timestamp`:** null (finalisation unverifiable).
- **News coverage for the `nasdaq_exteral_data.csv` source:** "covered" for every universe issue from 2009-04-08 to 2023-12-28. This **assumes** crawl completeness, which cannot be verified; marked PROVISIONAL in Phase 2 outputs.

### D-045 · Phase 3 contract extension: universe membership
- **Status:** ACCEPTED 2026-12-16 (engineering)
- **Decision:** `Phase3Inputs` takes optional membership intervals `(security_id, start_date, end_date)`. Samples are created only for origins inside membership. Bars outside membership still feed history (features and thresholds).

### D-033 · FNSPID price vintage seams
- **Status:** PROPOSED
- **Decision:** The gap target is not constructable on the first session after 2020-04-01, 2020-06-19 or 2020-07-02 for any ticker. The adjustment basis changes there. This voids 18,232 rows.
- **Implementation:** `marketpulse.audit.corporate_actions.vintage_seam_expr` (tested).

### D-034 · Open-price definition for the gap target
- **Status:** ACCEPTED 2026-12-16 (by delegation).
  - The gap target uses **the daily open delivered by the primary label source**: FNSPID/Yahoo-derived `open` for Track R.
  - The source is recorded in the target-definition version.
  - The exchange convention (opening auction vs first trade) is **unverified**.
  - Any change of label source creates a new target-definition version. Sources are never mixed within one series.
- **Finding:** FNSPID and Alpha Vantage IBM opens disagree by more than 0.1% on 17–19% of 2006–2008 sessions.
- **Decision needed:** Which open defines the target: the official primary-listing opening auction, or the consolidated first trade? Then document each source's convention.

### D-035 · Massive as a model-training source
- **Status:** UNRESOLVED (blocking)
- **Finding:** Massive Market Data Terms §5(g) (last updated 2026-11-03) prohibit using Information to train ML models unless expressly permitted. Individual plans also bar display to anyone but the subscriber.
- **Decision needed:** Obtain written permission or a business licence, or restrict Massive to private operational display.

### D-036 · FNSPID price identity
- **Status:** ACCEPTED 2026-12-16 (by delegation), **amended**.
  - No external point-in-time listing source is obtainable, so `issue_id` = ticker + segment.
  - A ticker's history is split into a new segment wherever consecutive bars are more than 90 calendar days apart (e.g. NET 2018-02-28 → 2019-09-13).
  - The security master records each segment's ticker validity dates.
  - Renames across different tickers (FB/META) cannot be linked; this is documented as a limitation.
- **Finding:** Price files are keyed by ticker only. Reuse merges issuers (NET). Renames are not linked (FB, META absent). NVDA, UNH and BRK-B are absent.
- **Decision:** Research-universe membership (D-014) must come from an external point-in-time listing source, mapped to `issue_id`. Tickers with internal calendar holes longer than 90 days are split into separate candidate issues pending review.

## Added 2026-12-20 (finishing the research track; decisions by delegation (owner, 2026-12-20: "Decide by delegation"))

### D-049 · LightGBM dependency (Phase 5 M2, Phase 6)
- **Status:** ACCEPTED 2026-12-20 (owner chose "LightGBM + FinBERT").
- **Purpose:** gradient-boosted trees for the M2 candidate. Uses the `l1` objective for median forecasts, `quantile` with α = 0.9 for q90, and `binary` for event probabilities.
- **Installed:** `lightgbm 4.7.0`, with its required dependency `scipy 1.17.1`. Optional group `[ml]`.
- **Gate evidence (2026-12-20, `.venv`):** both import, and a deterministic `l1` model trains and predicts. Nothing was blocked by Application Control. Determinism: `deterministic=true`, `force_row_wise=true`, fixed seed and thread count. Two fixture runs give identical prediction hashes (`tests/integration/test_phase5_fixture.py`).

### D-050 · NLP stack (torch + transformers): blocked and removed
- **Status:** ACCEPTED 2026-12-20 (record of a failed dependency gate).
- **Attempted:** `torch 2.16.0+cpu` from the PyTorch CPU index, plus `transformers 5.27.1` and its dependencies, for FinBERT (D-023).
- **Result:** `torch._C` was refused by Windows Application Control.
- **Action:** all 23 newly installed packages were uninstalled and setuptools was restored to 65.5.0; `pip check` is clean. No `[nlp]` group was added.
- **Revisit:** only if the workstation policy changes.

### D-051 · Phase 5 specification v1.1
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation"), with the amendments in `docs/PHASE_5_SPECIFICATION.md` §14:
  - M2 budget of 12 configurations, not 30;
  - M3 (XGBoost) and M4 (random forest) not run;
  - q90 added through LightGBM quantile, with Q0 (the trailing-252 empirical q90) as its reference;
  - C4b and the secondary expanding schedule not run;
  - M1 continuous ε set at the 1st percentile of positive targets;
  - final M2 rounds set to the median fold best iteration;
  - a label firewall;
  - a single joint test unlock (D-052).

### D-052 · Single joint test unlock for Phases 5–7
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation").
- **Decision:** the test window is unlocked **once**, after the Phase 5, 6 and 7 pre-registrations **and** their freeze files are committed, so no phase's choices can be influenced by another phase's test results. `scripts/research/unlock_test.py` checks readiness (`marketpulse.ml.testlock`): clean tree, everything committed, no earlier unlock. It then appends one entry per pre-registration to `reports/phase5/test_access_log.jsonl` and runs the three evaluations. Each evaluation refuses to reveal test labels without its logged entry.


### D-053 · Phase 6 specification v1 (news value)
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation").
- **Decision:** `docs/PHASE_6_SPECIFICATION.md` v1, pre-registered in `experiments/preregistrations/phase6_v1.md`.
  - Configurations: A (the frozen Phase 5 primary model), B (N1 news + calendar, no price history), C (A + N1).
  - **Ceteris paribus:** B and C reuse A's family, hyperparameters, rounds and seed. No Phase 6 search. This replaces the research plan's "best-on-validation model per configuration", so that news value is not mixed with extra tuning.
  - Ladder: N1 activity only. N2 is infeasible (D-023, D-050); N3 does not apply.
  - Primary family P1–P4 = C vs A (pinball at τ = 0.5 for continuous tasks, Brier for events). D-016 procedure; Holm within this family; TOST only where D-046 allows. H3 is a descriptive range-minus-gap contrast.
  - Claims are limited to the date-only lagged FNSPID class (D-039). Verified-time news is "not testable".

### D-054 · Live project monitor (operator tool)
- **Status:** ACCEPTED 2026-12-20 (owner request: "make a real time dashboard of everything so that i can actually see what is going on").
- **Decision:** a separate Streamlit app, `app/monitor/Monitor.py`, launched by `scripts/monitor/run_monitor.py` on 127.0.0.1:8502. It is an operator tool, not part of the forecast product.
  - It reads repository files only: logs, stage markers, the to-do list, the decision log, gate documents, git and the pytest JUnit file. It also probes the Phase 8a services on 127.0.0.1 and lists this project's Python processes. It writes nothing.
  - It does not go through the forecast API (D-021), because it serves no forecast data.
  - Test-window results appear only after the logged joint unlock (D-052, D-048). News text is never read (D-025). Other programs' processes are never listed.
  - No new dependency: Streamlit, Altair and pandas are already installed (D-047).
- **Live market data is out of scope:** there is no licensed live feed, and Mode B is blocked (D-022).

### D-055 · Phase 7 specification v1 (reliability and robustness)
- **Status:** ACCEPTED 2026-12-20 by delegation (owner, 2026-12-20: "Decide by delegation").
- **Decision:** `docs/PHASE_7_SPECIFICATION.md` v1, pre-registered in `experiments/preregistrations/phase7_v1.md`.
  - Static Platt (primary) and isotonic calibrators are fitted on the calibration partition only (D-028). The q90 static arm is a split-conformal offset fitted on the calibration partition.
  - **H5:** online Platt vs static Platt (Brier, DM-HAC), and ACI vs static conformal (absolute coverage error, stationary bootstrap). Holm over the four tests.
  - **H4:** slope and intercept in the high-volatility regime minus the other regimes (D-027 proxy), stationary bootstrap. Holm over the four tests.
  - No equivalence claims. The shift analysis follows research plan §10 and is descriptive.
  - The joint unlock script commits the unlock log and then each phase's test outputs, so every evaluation runs on a clean, recorded revision (D-052).

### D-056 · Phase 5 M1 numerical blow-up on GAP_CONT fold Y2017 (recorded, selection kept)
- **Status:** ACCEPTED 2026-12-20 by delegation (engineering record).
- **Finding:** in Phase 5 selection (`reports/phase5/select_manifest.json`, clean revision `6cd3f9c`), every M1 ridge configuration for GAP_CONT has an astronomically large loss on fold Y2017 (1e82 to 1e291). Standardised features in that year fall far outside the fit range, and the log-target retransform `exp(z) − ε` explodes. No other task or fold is affected. The M1 GAP_CONT fold scores are therefore not meaningful.
- **Decision:** the pre-registered selection stands unchanged. The selected model is M2_F2 for all four tasks; for GAP_CONT, M2 also has the lowest VAL-fold loss (0.00660 vs 0.00715 for the best M1). No test data had been accessed. The code is not patched mid-protocol. Every Phase 5 report flags M1 GAP_CONT results as numerically unstable. Bounding the linear predictor (or clipping standardised features) is a candidate fix for any later `phase5_v2` experiment.

### D-057 · Phase 5 q90 secondary comparison: reporting defect and post-unlock correction
- **Status:** ACCEPTED 2026-12-25 by delegation (engineering record; owner, 2026-12-20: "Decide by delegation").
- **Finding:** after the joint unlock (D-052), `reports/phase5/test/q90.csv` compared `Q0_trailing252_q90` with itself (relative improvement 0, DM p = 1). The evaluator took the first model name ending in `_q90`, and `Q0_trailing252_q90` matches that pattern. The q90 point metrics in `reports/phase5/test/test_metrics.csv` are unaffected (M2_F2_q90 pinball 0.002850 vs Q0 0.003263 for range, 0.002093 vs 0.002245 for gap). The primary comparisons, the selection, the predictions and Phases 6 and 7 do not use this code path.
- **Decision:** fix the selector (`phase5.ml_q90_model`, with a regression test). Recompute only this pre-registered secondary comparison with `scripts/research/q90_correction.py`. It uses the frozen predictions (hash-checked) and the already-unlocked labels, and it requires the logged unlock. It writes to `reports/phase5/test/corrections/` with the label "POST-UNLOCK CORRECTION D-057". The original `q90.csv` is kept unchanged. No model, prediction or primary result changes, and there is no choice involved that the test data could have influenced, because the comparison is the one pre-registered in `experiments/preregistrations/phase5_v1.md` §q90.
