# MarketPulse Phase 5: Market-Only Machine Learning

**Document type:** Phase implementation specification · **Version:** 1.1 · **Date:** 2026-12-17, amended 2026-12-20 · **Status:** ACCEPTED 2026-12-20 by delegation (D-051), with the amendments in §14. Execution is gated (§2). · **Predecessor:** [PHASE_4_GATE_DECISION.md](PHASE_4_GATE_DECISION.md) · **Review inputs:** [DELEGATED_DECISIONS_REVIEW_2026-12-17.md](decisions/DELEGATED_DECISIONS_REVIEW_2026-12-17.md)

**Scope:**

- **In:** market-only ML models for the four MarketPulse tasks, compared against the strongest Phase 4 baselines.
- **Out:** news features (Phase 6), probability calibration (Phase 7), dashboard and API (Phase 8), deep learning without a pre-registered need.

---

## 1. Purpose and research question

Phase 5 answers one question per task:

> Does a market-only machine-learning model forecast next-session range, gap and unusual-event risk **better than the strongest simple baseline**, as measured on the locked 2022–2023 test window?

The comparison target is the **strongest** baseline, not persistence. Beating C0 alone is not evidence of ML value: every Phase 4 baseline already beats C0 by 12–29%.

A Phase 5 GO does **not** require ML to win. It requires a valid, pre-registered, reproducible comparison. "ML is not better than EWMA-5" is a legitimate result.

## 2. Entry gates (all must PASS before any real-data fit)

| ID | Gate | Evidence required |
|---|---|---|
| P5-G1 | Phase 4 gate CONDITIONAL GO or GO **on the universe version Phase 5 will use** | If D-014v2 is accepted: Phase 2–4 rebuilt on `mp-universe-liquid200-v2`, Phase 4 rerun, both universes reported |
| P5-G2 | Owner decisions recorded | D-014v2 accepted or rejected; D-046 accepted or rejected; this specification ACCEPTED |
| P5-G3 | Clean source revision | Phase 4 rerun and every Phase 5 run on a committed tree (`dirty: false` in manifests) |
| P5-G4 | Environment | Each ML library imports from `.venv` under Windows Application Control, with a decision-log entry stating its purpose (§6.4). A blocked library is dropped and the drop recorded, never worked around. |
| P5-G5 | Reference baselines fixed | §4 rule applied and the resulting references written to the pre-registration **before** any ML fit |
| P5-G6 | Pre-registration committed | `experiments/preregistrations/phase5_v1.md` (§9) committed. Its commit hash precedes every Phase 5 run manifest. |
| P5-G7 | Test window untouched | No Phase 5 code path has read test-partition labels. Precheck verifies there is no Phase 5 test-access log entry. |

If any gate fails, write `docs/PHASE_5_PRECHECK_REPORT.md` (PASS / FAIL / BLOCKED / NEEDS REVIEW per gate) and stop. Synthetic-fixture tests may still be written; fixture metrics are never reported as performance.

## 3. Tasks and data

| Task | Phase 3 view | Target | Primary loss |
|---|---|---|---|
| RANGE_CONT | `range_continuous/market_only` | `y_range_log` = ln(H/L) | MAE |
| GAP_CONT | `gap_continuous/market_only` | `y_gap_abs_log` = \|ln(O/C_prev)\| | MAE |
| RANGE_EVENT | `range_event/market_only` | `y_range_event` | Brier |
| GAP_EVENT | `gap_event/market_only` | `y_gap_event` | Brier |

- Partitions are those of `configs/splits/split_v1.yaml` (FINAL): train 2010–2018, validation 2019-01-02 to 2020-06-29, calibration 2020-07-01 to 2021-12-30 (**reserved for Phase 7; not used**), test 2022–2023.
- Targets, thresholds, cutoff and universe are not changed in Phase 5.
- **No news field may enter any Phase 5 design matrix.**

## 4. Reference baselines (comparison targets)

**Rule, fixed here.** For each task, the **primary reference** is the Phase 4 baseline with the **lowest primary loss on the validation partition** of the universe version used, computed from the Phase 4 run manifest. Test results never enter this choice.

| Task | Primary reference (v1 validation; re-derive if v2 is adopted) | Co-reference | Always reported |
|---|---|---|---|
| RANGE_CONT | **C3 EWMA-5** (validation MAE 0.00878) | **C4 HAR-inspired** (0.00886; strongest fitted baseline) | C0 |
| GAP_CONT | **C2 median-20** (validation MAE 0.00686) | — | C0 |
| RANGE_EVENT | **E1 logistic** (validation Brier 0.0684) | — | E0 smoothed |
| GAP_EVENT | **E1 logistic** (validation Brier 0.1231) | — | E0 smoothed |

Notes:

- Phase 4's **test** winners (C4 for range, C2 median-60 for gap) are deliberately **not** used. Choosing them would be test-informed selection.
- **C4b** (PROPOSED, review §4) is C4 with ε = training 1st percentile of positive gaps. It may be added as an *extra* reference for GAP_CONT only if pre-registered and evaluated on validation like any other model. It cannot replace the primary reference after test results are seen.

## 5. Features

| Set | Contents | Purpose |
|---|---|---|
| **F1 HAR-subset** | Origin target value; 5/20/60-session mean and median of range and gap; EWMA-5/20 of the target series (recomputed point-in-time); `log_volume`, `volume_z_20` | Low-dimensional, interpretable |
| **F2 all market** | All 62 Phase 3 market features (`docs/PHASE_3_DATA_DICTIONARY.md` §4) plus F1's EWMAs | Full market information |
| Event extras | Ratios of recent range/gap statistics to the origin threshold (`range_thr` / `gap_thr`), as in E1 | Thresholds are origin-time quantities, not labels |

Rules:

- Features are origin-time only (Phase 3 truncation-tested).
- Any transform fitted to data (scaling, imputation, winsorising, target encoding) is fitted on fit rows only.
- No feature search beyond F1 vs F2.
- `security_id` must not be a feature. Issue-relative transforms (a feature divided by its own trailing median) are allowed only if computed point-in-time.

## 6. Candidate models

| ID | Model | Continuous objective | Event objective | Notes |
|---|---|---|---|---|
| M1 | Regularised linear (ridge / elastic-net) on F1 and F2 | L1-consistent: ridge on log-target with median retransform, or quantile (τ = 0.5) linear | L2-logistic (extends E1 to F2) | Interpretable; NumPy implementation acceptable (D-042 precedent) |
| M2 | **LightGBM** on F2 | `objective = l1` (median-consistent with MAE) | `binary` | Primary ML candidate |
| M3 | XGBoost on F2 (optional) | `reg:absoluteerror` | `binary:logistic` | Only if M2 is feasible and the budget allows |
| M4 | Random forest (optional) | — | — | Low priority; median-consistency is not natural |

### 6.1 Selection protocol (time-series, no test access)

- **Rolling-origin folds** inside train and validation (review §3):
  - fold *k* fits on train-partition target sessions < Jan 1 of year *k* and evaluates on year *k*, for *k* ∈ {2015, 2016, 2017, 2018};
  - a fifth fold fits on all of train and evaluates on the frozen validation partition;
  - every fold has a one-session embargo.
- **Selection score** = mean primary loss across the 5 folds. The frozen-validation fold is reported separately and breaks ties.
- **Search budget, fixed:** at most **30 configurations per model × task × feature set**, random search with seed 20261217, over the declared ranges below. Early stopping uses only the fold's evaluation year.
  - LightGBM: `num_leaves` 15–127, `learning_rate` 0.01–0.1, `min_data_in_leaf` 100–5000, `feature_fraction` 0.5–1.0, `lambda_l2` 0–10, at most 2,000 rounds.
- **Best model per task** = the lowest selection score across all candidates. Exactly **one** ML model per task enters the primary comparison.

### 6.2 Final fit and schedules

- **Primary (static, matching D-041):** refit the selected configuration on the **full train partition** and forecast validation and test.
- **Secondary (PROPOSED, review §4):** annual expanding refit using only target sessions before each forecast year. Applied identically to the ML model, C4 and E1. Reported as secondary; never used for selection.

### 6.3 Output constraints

- Continuous forecasts ≥ 0 (clip and log counts).
- Event probabilities in (0, 1).
- No calibration step (Phase 7). Raw probabilities are reported with reliability tables, labelled descriptive.

### 6.4 Dependencies

- `lightgbm` (and optionally `xgboost`) require decision-log entries and the P5-G4 check.
- System Python on this workstation already imports lightgbm 4.7.0 and xgboost 3.2.0; `.venv` is untested. DuckDB was blocked there.
- scikit-learn stays optional. If it is not added, M1 and the metrics stay NumPy.

## 7. Evaluation (test window, single unlock)

1. **Primary comparisons (4):** best ML model vs the §4 primary reference, one per task, on **common rows**.
   - Statistic: per-date mean loss difference, with a stationary block bootstrap 95% CI (mean block 20, 1,000 draws, seed 20261216, the same as Phase 4).
   - **Holm correction** across the 4 comparisons at family-wise α = 0.05.
2. **Equivalence:** δ = 2% relative (D-017).
   - If D-046 is accepted, the validation-estimated CI half-width decides per task whether equivalence is attainable.
   - Expected from the review: attainable for range and events, **not for gap MAE**, so gap may only be "better", "worse" or "inconclusive".
3. **Secondary (labelled exploratory):**
   - ML vs C4 (range co-reference) and vs C0 / E0.
   - F1 vs F2.
   - Static vs expanding schedule.
   - RMSE, log loss, PR-AUC, ROC-AUC.
   - Per-security and macro averages.
   - Per-regime descriptive slices: ex-ante regime from the benchmark-free cross-sectional median of trailing-20 range, terciles frozen on train.
4. **Coverage:** every model's eligible and forecast rows and reason codes, reconciled as in Phase 4.
5. **Interpretation:** permutation importance on the **validation** partition only, described as association, never causation.

## 8. Leakage, chronology and reproducibility tests

| Test | Requirement |
|---|---|
| Truncation invariance | ML predictions for origin *T* are identical when data after *T* is removed (fitted model held fixed). Run on the fixture and on a real 12-issue subset as in Phase 3. |
| Fit isolation | Every fit asserts its rows come from permitted partitions and years (fold-aware). Mutating validation or test labels leaves fitted parameters unchanged. |
| Target exclusion | No `y_*` column, threshold-derived label or future field is in any design matrix (schema test) |
| Mutation checks | Inject (a) a t+1 feature and (b) fitting on test rows. The suites must fail. |
| Determinism | Fixed seeds, `deterministic = true`, fixed thread count. Two runs give identical prediction hashes. |
| Fixture integration | End-to-end on the synthetic fixture; outputs stamped `SYNTHETIC - NOT PERFORMANCE EVIDENCE` |

## 9. Pre-registration and test-unlock protocol

`experiments/preregistrations/phase5_v1.md` must contain, **committed before any real-data fit**:

- universe version, Phase 3 lineage hash, split hash;
- §4 references with their validation losses;
- feature sets, model list, search ranges, budget, seeds;
- fold definitions, selection score, tie-break;
- primary comparisons, Holm, δ, the D-046 decision, secondary list.

Test access happens through one command (`mp5.py evaluate --unlock-test`). It appends to `reports/phase5/test_access_log.jsonl` (time, revision, pre-registration hash) and refuses a second unlock for the same pre-registration. Any change after unlock is a **new** pre-registration (v2), and the v1 result stays reported.

## 10. Deliverables

- `src/marketpulse/ml/` (models, folds, search, fit/predict), `configs/ml/phase5_v1.yaml`, `scripts/phase5/mp5.py` (`precheck | select | fit | evaluate [--unlock-test] | --fixture`).
- Tests as in §8.
- `reports/phase5/`: selection results per fold, final metrics, head-to-head, per-security, coverage, importance, run manifests. Large prediction files go to gitignored Parquet.
- A model card per selected model.
- `docs/PHASE_5_GATE_DECISION.md` with:
  - executive decision;
  - revision and environment;
  - gate evidence;
  - references and pre-registration hash;
  - models tried and dropped, with reasons;
  - selection results;
  - test metrics for the 4 tasks;
  - Holm-adjusted verdicts and equivalence;
  - coverage reconciliation;
  - leakage, determinism and mutation results;
  - limitations;
  - prerequisites for Phase 6.

## 11. Acceptance criteria

**GO** requires all of:

- every §2 gate PASS;
- all four tasks evaluated with a pre-registered ML model, or infeasibility documented and approved;
- selection used no test data (access log shows a single post-freeze unlock);
- §8 tests pass, including mutation detection;
- a deterministic rerun matches;
- limitations and negative or inconclusive results reported.

**CONDITIONAL GO** if inputs remain conditional (universe survivorship, unverified bar finalisation, assumed news coverage) or an optional model was dropped.

## 12. Prohibited actions

- Using news features, or starting Phase 6.
- Choosing references, features, hyperparameters or models using test data.
- Altering targets, thresholds, universe, cutoff or splits without an ACCEPTED decision-log entry.
- Using the calibration partition (reserved for Phase 7).
- Claiming superiority from point estimates without the §7 procedure, or claiming equivalence where D-046 says it is unattainable.
- Reporting fixture metrics as results; suppressing failed or unfavourable models.

## 13. Open items for the owner

1. Accept or reject **D-014v2** (universe deny-list). It decides whether Phase 2–4 are rebuilt before Phase 5.
2. Accept or reject **D-046** (precision rule).
3. Accept this specification, including the PROPOSED rolling-origin folds, C4b and the secondary expanding schedule.

## 14. Amendments in v1.1 (ACCEPTED 2026-12-20 by delegation, D-051)

All amendments were made before any Phase 5 real-data fit. Their only data inputs are the Phase 4 v2 validation ranking and synthetic timing runs.

| # | Section | Amendment | Reason |
|---|---|---|---|
| 1 | §2 P5-G1 | D-014v2 accepted: Phase 2–4 were rebuilt on `mp-universe-liquid200-v2` and both universes are reported (`docs/PHASE_4_V2_GATE_NOTE.md`). The §4 references re-derived on v2 are the same models. | Owner decision |
| 2 | §6.1 | M2 search budget is **12** configurations per task, not 30. Ranges are unchanged; seed 20261217. | About 50–80 ms per boosting round on 450k rows (synthetic timing). 30 configurations would need about 6 hours per pass on one workstation. |
| 3 | §6 | M3 (XGBoost) and M4 (random forest) are not run. | Optional in v1.0. XGBoost is not installed in `.venv`. |
| 4 | §6, PRD §8.5 | **q90 added** for range and gap: LightGBM `objective=quantile, alpha=0.9` with the task's best M2 configuration. Rounds come from early stopping on the validation partition. Its reference is **Q0**, the trailing-252 empirical q90, which is exactly the origin event threshold (k = 227 of 252; research plan §4 B3). It is evaluated by pinball loss at τ = 0.9, coverage and width, as a secondary comparison (not in the Holm family). | The PRD asks for P50 and P90. v1.0 had only the median. |
| 5 | §4 | C4b is not added. | Optional in v1.0 |
| 6 | §6.2 | The secondary annual expanding schedule is not run. Static fit on train only (D-041). | Compute; secondary in v1.0 |
| 7 | §6 M1 | Continuous M1 = ridge on z = ln(y + ε), with ε = the 1st percentile of positive fit-row targets (research plan §4 B5) and the median retransform. λ grid {1e-4, 1e-3, 1e-2, 1e-1, 1}. Event M1 = L2 logistic, λ grid {1e-5, 1e-4, 1e-3, 1e-2}. Both are on the mean-loss scale with standardised features. | Make M1 concrete |
| 8 | §6.2 | Final M2 rounds = the median, over the 5 folds, of the fold's early-stopped best iteration for the selected configuration. Every candidate family's best configuration (M1-F1, M1-F2, M2-F2) is refitted on train. The selected one is primary; the others are secondary comparisons. | Make the final fit concrete |
| 9 | §8 | **Label firewall:** every Phase 5 stage except `evaluate` reads views through `ml.tasks.load_view(reveal_test=False)`, which nulls every test-row label before modelling code sees the frame. Reference predictions are read without their stored labels. | Defence in depth for P5-G7 |
| 10 | §9 | **Single joint unlock (D-052):** `mp5.py evaluate` runs only after `scripts/research/unlock_test.py` has logged one unlock per pre-registration. That needs the Phase 5, 6 and 7 pre-registrations and freeze files committed. | No phase's choices can depend on another phase's test results |
| 11 | §7.3 | The per-regime slices use the D-027 proxy (cross-sectional median of `range_log_mean_20`, terciles frozen on train). | D-026 unresolved |

