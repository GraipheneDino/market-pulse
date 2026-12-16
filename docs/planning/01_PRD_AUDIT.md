# 01 · PRD v2.0 audit

**Date:** 2026-12-16 · **Subject:** [PRD.md](../../PRD.md) v2.0 · **Status tags:** see [planning README](README.md)

## 0. Evidence inspected

| Item | How | Result |
|---|---|---|
| PRD v2.0 | Full read (1,585 lines) | Basis of this audit |
| Repository tree | `ls`, `find -maxdepth 3` | No `docs/`, no `src/`, no `tests/`, not a Git repository |
| Prior context | Read `CONTEXT.md`, `README.md`, `CHANGELOG.md`, `MarketPulse_Project_Guide.md`, `configs/*.yaml`, `reports/audits/PHASE_0_REVIEW_2026-11-29.md`, `.agents/skills/ponytail`, `.agents/skills/science-review` | Adopted Phase 0 pilot for CAT/KO exists (see §2) |
| Phase 0 checker | `python -B scripts/check_phase0.py` | **12 tests ran: 1 failure, 3 errors**, all caused by missing `docs/phase-0/*` files |
| Skill validator | `python -B scripts/validate_skills.py` | **Crashes**: `docs/SKILL_ROUTING_TESTS.md` not found |
| Config integrity | `sha256sum configs/forecast.yaml configs/universe.yaml scripts/check_phase0.py` | All three match the hashes recorded in the 29 Nov review |
| Python environment | Import probe | Python 3.11.9. Present: numpy 2.4.6, scikit-learn 1.9.0, lightgbm 4.7.0, xgboost 3.2.0, jsonschema 4.26.0. **Missing:** pandas, polars, pyarrow, duckdb, statsmodels, arch, pandera, fastapi, streamlit, mlflow, exchange_calendars, transformers, torch, pytest |
| FNSPID GitHub README | WebFetch, 2026-12-16 | Scale "29.7 million stock prices and 15.7 million financial news records for 4,775 S&P500 companies", 1999–2023. Files `Stock_price/full_history.zip`, `Stock_news/nasdaq_exteral_data.csv`. Disclaimer prohibits commercial use without authorisation. A note dated 2025-07-24 says rights "are released". Column names and price adjustment are not stated. |
| FNSPID Hugging Face card | WebFetch, 2026-12-16 | Card text states CC BY-NC 4.0 (no YAML licence tag), total 29.6 GB. Viewer schema: `Date, Article_title, Stock_symbol, Url, Publisher, Author, Article, Lsa_summary, Luhn_summary, Textrank_summary, Lexrank_summary`. Sample `Date` values: `"2020-06-05 06:30:54 UTC"`, `"2020-05-22 00:00:00 UTC"`. The viewer failed with a parse error, so the preview is partial. |
| arXiv 2402.06698 | WebFetch, 2026-12-16 | Paper licence CC BY 4.0. This applies to the paper, **not** the dataset. Submitted 2024-02-09. |
| PRD ref. 3 (Takham et al.) | WebFetch, 2026-12-16 | Exists: *Machine Learning and Knowledge Extraction* 8(12):425, DOI 10.3390/make8120425, published 2026-12-04. Its relevance is that a negative result needs a separate equivalence assessment, not only a non-significant difference. |

## 1. Headline findings

1. **The repository cannot currently reproduce its own Phase 0 evidence.** The canonical spec, decision log, output schema, prospective split and checklist plan are all missing. The checker that previously passed 12/12 now fails. Nothing is under version control, so this loss cannot be undone from history. *(R-01 to R-03)*
2. **PRD v2.0 and the adopted Phase 0 pilot disagree on six frozen choices.** These are the cutoff, target transform, event threshold, universe, scope (gap target, news) and the role of FNSPID. The PRD does not say it supersedes the pilot. *(§2, decision D-000)*
3. **The FNSPID `Date` field is already visibly suspect.** Preview values include exact `00:00:00 UTC` midnights next to second-precision times. 00:00 UTC is exactly 20:00 EDT, which is the PRD cutoff, so placeholder midnights would sit exactly on the inclusion boundary during daylight time. *(F-01, U-01)*
4. **The PRD has no fallback if Class A (verified point-in-time) news turns out to be scarce.** Its primary research question then cannot be answered at the strict standard it requires. *(C-11)*
5. **The PRD formulas in §4.1, §4.2 and §4.4 are corrupted** by Markdown rendering artifacts (`\text` followed by `=====`, and `Q^_` with no index). A corrected restatement is in §10. *(C-01)*
6. **The licence position is contradictory, and article copyright sits with third-party publishers**, whatever licence the dataset carries. *(U-05)*
7. **Several outputs can contradict each other on screen**: quantile crossing, and a P90 forecast that disagrees with the event probability. *(C-07)*
8. **The PRD lists many metrics but names no primary metric or test per hypothesis.** Without pre-registration, H1–H3 are open to forking-path selection. *(M-13)*

## 2. Conflicts with the adopted Phase 0 pilot

Source: `configs/forecast.yaml` and `configs/universe.yaml` (hash-verified), plus the 29 Nov review. The full specification behind them is missing.

| Topic | Phase 0 pilot (adopted 2026-11-20) | PRD v2.0 | Consequence | Proposed reconciliation |
|---|---|---|---|---|
| Cutoff | 18:00:00 America/New_York, inclusive | 20:00 ET (§5.1, "proposed") | News, feature and target eligibility all shift. NYSE Daily TAQ is typically available at 20:30 ET (cited in the review). | One cutoff for v2. 20:00 ET is PROVISIONAL pending the provider delivery-time evidence in D-003. |
| Range target | `(H−L)/L`, fractional | `ln(H/L)` | Monotone transform, since `ln(H/L) = ln(1 + (H−L)/L)`. Quantiles map exactly between the two; means and MAE do not. | Model and score on `ln(H/L)`. Display `100(e^R − 1)`, which equals the pilot's percentage. |
| Event threshold | 54th smallest of 60 prior valid ranges, strict exceedance | Rolling P90 of 252 prior valid observations | Event prevalence and stability differ. 252 sessions needs about one year of history before the first label. | PRD 252-session P90 as primary. 60-session rule as a pre-declared sensitivity analysis. |
| Universe | 2 issues (CAT, KO), prospective from 2026-11-20, never projected backward | Historical research universe (§6.6) plus user watchlist | The pilot has no historical backtest. The PRD's research is historical (FNSPID, 1999–2023). | Two tracks: **Track R** (historical research, FNSPID era) and **Track P** (prospective CAT/KO forward test, Mode B). Both use one target contract. |
| Scope | Market-only, no gap target | Range, gap, two events, news | The pilot spec has no gap contract | Extend the contract. The pilot has collected zero snapshots, so re-versioning it now invalidates no evidence. |
| FNSPID | Optional ("used… or not at all") | Mandatory (§6.1) | — | PRD governs |
| Splits | Prospective 2027 blocks (validation 24 Jun–15 Oct, test 18 Oct–13 Dec 2027) | Train/val/cal/test, chronological | The 2027 reservation is genuinely untouched future data | Keep it as Track P's prospective test. Re-version its hash under the reconciled contract. |

## 3. Repository-state findings

| ID | Finding | Evidence | Severity |
|---|---|---|---|
| R-01 | `docs/` is missing. Links in README, the Project Guide and the review are broken, including `docs/phase-0/PHASE_0_SPEC.md`, `DECISION_LOG.md`, `PHASE_1_HANDOFF.md`, `docs/DATA_SOURCE_AUDIT.md`, `docs/forecast-output.schema.json`, `docs/phase-0/prospective-split-2027-v1.json` and `MarketPulse_Phase_Checklist_and_Assurance_Plan.md` | `ls docs` returns no such directory | Critical |
| R-02 | The Phase 0 checker and the skill validator fail | See §0 | High |
| R-03 | No version control | `git status` returns not a repository | Critical. It is the most likely cause of R-01. |
| R-04 | `configs/*.yaml` contain JSON | File content | Low. JSON is valid YAML, but the extension misleads. |
| R-05 | Core libraries are not installed. No `pyproject.toml` or lockfile. | Import probe | Medium |
| R-06 | The task prompt names `docs/PRD.md`, but the PRD is at the repository root | `ls` | Low |
| R-07 | Two skill systems: `.agents/skills` (Codex) and the new `.claude/skills` | Tree | Low. Routing must be documented. |

## 4. Internal contradictions and defects in the PRD

| ID | Sections | Issue | Why it matters | Resolution path |
|---|---|---|---|---|
| C-01 | §4.1, §4.2, §4.4 | Formulas are corrupted: `\text =====`, `Q^_ ===`, `Y^_ ===` | Two developers could implement different thresholds | Adopt the restatement in §10 (D-004, D-005, D-007) |
| C-02 | §8.4 vs §7.2 | "Comparable eligible samples" for News-Only vs Market-Only, but News-Only is undefined on zero-news days | Either the sample is restricted (and stops representing product use) or zero-news handling decides the result | Pre-declare a primary full sample with explicit zero-news encoding, plus a secondary news-day subsample (D-016) |
| C-03 | §5.1 vs §6.2 B | The 20:00 cutoff exists to use after-hours news, but date-level records cannot be placed relative to it | Lagging Class B news by at least one session strips most of its plausible gap relevance, so H3 becomes confounded with timestamp quality | Report news value **per timestamp class**. Never pool A and B in a headline claim (D-013). |
| C-04 | US-002, §11.2C vs §2.3, §9.3 | "Understand its contribution to the forecast" while news may add nothing | Showing attributions for a model with no validated news value implies a value that was never shown | Show news contribution only for model versions whose news increment passed the pre-registered test. Otherwise label it "news not used / not validated". |
| C-05 | §12.3 | PostgreSQL, MLflow, FastAPI and Streamlit are all listed, against "No dependency without a defined technical purpose" | PostgreSQL has no stated purpose in Mode A | D-019 |
| C-06 | §8.5 | Separate P50/P90 and event models can give mutually inconsistent outputs: P50 > P90 (quantile crossing), or a P90 forecast above the event threshold with event probability below 0.10 | The dashboard shows both side by side | D-024 |
| C-07 | §10.1 vs §10.4, H5 | One calibration period is fixed, yet calibration is also required "over rolling windows" and "adaptive procedures" are allowed | Adaptive calibration consumes test outcomes sequentially. That is legitimate only if it is strictly online and the protocol says so. | D-028 |
| C-08 | §6.1 vs §6.2 A | FNSPID is mandatory and strict point-in-time is the primary standard, but nothing says what happens if Class A is empty or too small | The primary research question could become unanswerable after months of work | Pre-declared fallback ladder in the [data plan §E](04_DATA_FEASIBILITY_PLAN.md) |
| C-09 | US-006, §6.6 | User-selected watchlist tickers may fall outside the research universe the model was validated on | Forecasts for unvalidated tickers would look identical to validated ones | Out-of-universe forecasts get status **Degraded** with reason `out_of_validated_universe` |
| C-10 | §11.1 vs §14.1 | "Latest eligible market-data timestamp" and "data freshness" mean different things in historical replay | Replay could present stale data as fresh | Define `as_of` semantics: in replay, freshness is relative to the replayed origin, never to wall-clock time |

## 5. Ambiguous definitions

| ID | Term or section | Ambiguity | Proposed resolution |
|---|---|---|---|
| A-01 | "valid trading-session observation" (§4.4) | Halts, zero volume, `H == L`, missing fields, early closes and suspended issues are not addressed | D-008 |
| A-02 | "rolling 90th percentile" (§4.4) | The interpolation method changes the threshold, and `>` vs `≥` is not stated | Order statistic k = ⌈0.9·n⌉ (227th of 252), strict exceedance (D-007) |
| A-03 | Gap after weekends and holidays | Overnight elapsed time varies from about 17.5 h to 4 or more days | Do not normalise the target. Add an elapsed-time feature and stratify reports (D-005). |
| A-04 | Gap on corporate-action ex-dates | Split and dividend mechanics create artificial or predictable gaps | D-006 |
| A-05 | Threshold indexing | The formula uses `R_{t−251..t}` labelled `Q_{t+1}`. It is computed at origin t from sessions up to and including t. | State this explicitly (§10) |
| A-06 | Cutoff boundary | Inclusive vs exclusive, behaviour if data is not final by 20:00, and early-close days | D-003 |
| A-07 | Target session after an unscheduled closure | Re-bind or withdraw? The pilot had a policy; the PRD is silent. | Withdraw the displaced forecast. Re-issue only for the actual next session, and only if timely. This inherits the pilot policy (D-003). |
| A-08 | Modelling unit | Per-ticker models vs a pooled panel | D-018 |
| A-09 | "Market regime" (§10.4, §10.6) | Undefined. Defining regimes with hindsight leaks information. | Ex-ante regime from benchmark trailing range, thresholds frozen on training data (D-027) |
| A-10 | Benchmark and sector context (§7.1) | No benchmark series, and no point-in-time sector taxonomy in FNSPID | D-026 |
| A-11 | Valid / Degraded / Unavailable (§13.2) | No concrete rules | Status rule table in the [architecture doc §4.13](02_ARCHITECTURE.md) |
| A-12 | Metric scale | Are MAE and RMSE computed on `ln` or on percentage scale? | Primary metrics on the log scale. Display scale for communication only. |
| A-13 | "Stale", "freshness" | No thresholds | Per-source staleness SLA, set after provider evaluation |

## 6. Missing technical specifications

| ID | Missing | Needed by phase |
|---|---|---|
| M-01 | Price adjustment policy (§6.4 says "establish") | 2 |
| M-02 | Minimum history for features, labels and model eligibility | 3 |
| M-03 | Train / validation / calibration / test dates | 3, frozen before any target statistic is computed |
| M-04 | Research universe rules | 1–3 |
| M-05 | Issue identity model. The PRD keys on `ticker`, but tickers are reused. | 2 |
| M-06 | Prediction record schema. The Phase 0 schema 0.1.0 is lost. | 3 (logical), 8 (API) |
| M-07 | Feature registry format (§7.4 lists fields but no format) | 3 |
| M-08 | Near-duplicate method and threshold, and ticker-relevance scoring | 6 |
| M-09 | FinBERT checkpoint, text field (headline vs body), compute budget for ~15.7M records on CPU | 6 |
| M-10 | Hyperparameter search budget and protocol | 5 |
| M-11 | Primary metric and test per hypothesis, and the equivalence margin | Before 4 |
| M-12 | API auth, rate limits, hosting target, budget | 8–9 |
| M-13 | Mode B retraining cadence and model-promotion rules | 9 |
| M-14 | Data-retention and content-display policy | 1 |

## 7. Unverified assumptions

| ID | Assumption implicit in the PRD | Current evidence | Status |
|---|---|---|---|
| U-01 | FNSPID `Date` carries a meaningful time of day | Preview shows `00:00:00 UTC` values next to second-precision values | UNRESOLVED. Audit required. |
| U-02 | The "UTC" suffix reflects a real UTC conversion | No documentation found | UNRESOLVED. DST-signature test ([data plan §A.4](04_DATA_FEASIBILITY_PLAN.md)). |
| U-03 | FNSPID price OHLC is consistently adjusted (or not) | Not stated by the source | UNRESOLVED |
| U-04 | "4,775 S&P500 companies" includes delisted and historical constituents | 4,775 > 500 suggests historical members, but this is not confirmed | UNRESOLVED |
| U-05 | Licensing permits storage, modelling, derived features and display | HF card says CC BY-NC 4.0. GitHub disclaimer prohibits commercial use without authorisation. The 2025-07-24 GitHub note says rights are "released". Publishers own article copyright regardless. | PROPOSED: treat as non-commercial, and never redistribute article text (D-025) |
| U-06 | Operational providers deliver finalised daily bars and timestamped news before 20:00 ET and are reachable from the owner's environment (Indonesia per the Project Guide) | Phase 0 probe: no HTTP response from a credential-free Alpaca request. NYSE Daily TAQ is typically available at 20:30 ET. | UNRESOLVED |
| U-07 | FinBERT is suitable and computationally feasible | Not measured | UNRESOLVED |
| U-08 | Enough Class A records exist to power H1–H3 | Unknown | UNRESOLVED. Count before freezing (no target access). |
| U-09 | The calendar library is accurate back to 1999 | Not tested | Fixture test (D-011) |
| U-10 | Pretrained text models carry no look-ahead knowledge | A model trained on text from after the forecast date can encode future facts | PROPOSED: record each model's training-corpus cutoff. Flag features from models whose corpus post-dates the origin. |

## 8. Data feasibility concerns

- **F-01, timestamp precision.** Midnight values may be date-only placeholders. 00:00 UTC is 20:00 EDT or 19:00 EST, so placeholders land on or just before the cutoff and would be wrongly admitted under an inclusive boundary.
- **F-02, content drift.** Text scraped in 2023 may contain post-publication updates, while `Date` shows the original publication time. That leaks content even when the timestamp is correct.
- **F-03, coverage drift.** News density by year and publisher is unknown. Coverage changes look like distribution shift and confound H4.
- **F-04, selection.** Companies with news coverage differ systematically from those without, and the universe may be news-selected.
- **F-05, scale.** About 29.6 GB, beyond comfortable in-memory pandas on a typical workstation. Use out-of-core scans with DuckDB.
- **F-06, regular-session extremes.** Daily-bar H/L may or may not be restricted to the regular session. The pilot could not verify this for any source.
- **F-07, back-adjustment leakage.** Prices adjusted as of download time embed future split information. Ratios are unaffected, but price-level filters (minimum price, dollar volume) become look-ahead.
- **F-08, the 2024–2026 gap.** FNSPID ends in 2023. Any later evaluation uses a different news source, which confounds model change with source change.
- **F-09, ticker reuse.** `Stock_symbol` is a single symbol per record, and symbols are recycled across issuers over 24 years.

## 9. Research-methodology risks

| ID | Risk | Mitigation (where specified) |
|---|---|---|
| RM-01 | Multiple comparisons: 2 targets × 2 tasks × 3 configurations × several models × 2 thresholds × 2 timestamp classes | Four pre-registered primary comparisons with Holm correction. Everything else exploratory ([research plan §7](05_RESEARCH_IMPLEMENTATION_PLAN.md)). |
| RM-02 | Cross-sectional correlation inflates effective sample size | Aggregate the loss differential per date, then run a HAC / block-bootstrap test over dates |
| RM-03 | Scoring-rule inconsistency: evaluating a conditional median with RMSE | MAE for P50, pinball for quantiles, Brier and log loss for probabilities. RMSE reported as secondary. |
| RM-04 | Negative results misread as "no effect" | Pre-declared equivalence margin. Report difference and equivalence tests separately (Takham et al. 2026). |
| RM-05 | Test-set contamination through repeated looks | Test access log, single unlock after model freeze |
| RM-06 | Calibration slice too small for a ~10% base rate | Pre-compute expected event counts per slice without looking at outcomes. Choose a slice length with enough expected events. |
| RM-07 | Regime defined with hindsight | Ex-ante regime variable (D-027) |
| RM-08 | Gap target near zero (`O = C` is common for low-priced or illiquid stocks) | No MAPE, no log-of-gap loss. Report the fraction of exact zeros. |
| RM-09 | News value confounded with timestamp class | Separate analyses per class (C-03) |

## 10. Proposed restatement of the target formulas (fixes C-01)

Notation: issue *i*; *t* is the origin session, the last completed regular session at the cutoff; *t+1* is the next scheduled regular session. All prices are on the basis set in D-006.

- Range: `R_{i,t} = ln(H_{i,t} / L_{i,t})`. Forecast `R̂_{i,t+1|t}`. Display `100·(exp(R̂) − 1)` percent.
- Gap (absolute): `G_{i,t} = | ln(O_{i,t} / C_{i,t−1}) |`, where *t−1* is the previous valid session. Signed `g_{i,t} = ln(O_{i,t} / C_{i,t−1})` is retained for analysis only. Display `100·(exp(Ĝ) − 1)` percent.
- Threshold computed at origin *t*: `Q^R_{i,t} = R_{(k)}` over the set `{R_{i,s}}` of the n = 252 most recent valid sessions s ≤ t. `R_{(k)}` is the k-th smallest value, with k = ⌈0.9·n⌉ = 227. If fewer than 252 valid sessions exist, the threshold is **null**.
- Event: `Y^R_{i,t+1} = 1[R_{i,t+1} > Q^R_{i,t}]`. Strict exceedance, ties = 0. Null if the threshold or the target is null.
- Gap threshold and event: identical construction on *G*.

## 11. Security and deployment requirements

Extracted (**REQ**): protect credentials, keep secrets out of Git, use environment-based configuration, apply access controls, avoid exposing restricted content, document retention (§13.3). Separate Mode A and Mode B, and apply the deployment gate (§14). Never imply live forecasting (§14.3).

Gaps (PROPOSED):

- Add `.env.example` and keep all keys server-side only.
- Pin dependencies with a lockfile.
- Add an optional secret scan before commit.
- Run the API read-only, with an auth token or network restriction once deployed.
- Display headline, publisher, timestamp and link, never full article text.
- Run Docker as a non-root user.
- Logs must never contain secrets or licensed body text.
- Record a retention period per source.
