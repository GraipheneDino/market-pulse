# Phase 4 gate decision: Statistical Baselines

**Date:** 2026-12-16 · **Specification:** `claude-prompts/MarketPulse_Phase_4_Statistical_Baselines_Specification_v1.0.md` · **Precheck:** [PHASE_4_PRECHECK_REPORT.md](PHASE_4_PRECHECK_REPORT.md)

## 1. Executive decision: **NO-GO**

**No baseline was fitted on real data, and no real performance result exists.** The Phase 4 entry gates fail: `mp4.py precheck` exits 3, with 11 of 12 critical checks not PASS.

Within the scope the prompt permits, the baseline **code** is complete and verified on synthetic data:

- C0–C4 and E0–E1 are implemented, with configuration, CLI, run manifests, model cards and 46 new tests.
- Three injected leaks were all detected.
- Fixture runs are deterministic.

Synthetic outputs are not performance evidence and are not reported as such.

## 2. Repository revision and environment

| Item | Value |
|---|---|
| Git | HEAD `db5ef133ecf419f946acedd3d7f3573b03ccc711` on `main` (remote `origin`). **Working tree dirty**: the Phase 4 files are uncommitted at the owner's request, and the prompt files moved to `claude-prompts/`. |
| Python and libraries | Python 3.11.9 · polars 2.2.0 · numpy 2.4.6 · pyarrow 26.0.1 · exchange_calendars 4.13.4 · PyYAML 6.0.5 |
| New dependencies | **None.** Logistic regression and metrics are implemented in NumPy (D-042). scikit-learn is absent from `.venv`, and DuckDB's DLL is blocked by Application Control on this machine. |
| Baseline config | `configs/baselines/baselines_v1.yaml`, SHA-256 `89becd78…cfb6f`, status PROPOSED (D-040) |

## 3. Phase 2 and Phase 3 gate evidence

| Gate | Evidence | Status |
|---|---|---|
| Phase 2 | `docs/PHASE_2_GATE_DECISION.md` absent; `data/curated/` absent | FAIL |
| Phase 3 real rerun | Only `data/processed/fixture_build` (input `fixture`) | FAIL |
| Phase 3 gate | `docs/PHASE_3_GATE_DECISION.md`: NO-GO | FAIL |
| Decisions | D-000, D-014, D-017, D-034 UNRESOLVED. D-015 only partially frozen (test window ACCEPTED). D-041 refit schedule UNRESOLVED. | FAIL / BLOCKED |
| Test window untouched | No real fit, no real label statistics in 2022-01-03 to 2023-12-28 | PASS |

## 4. Datasets

**BLOCKED.** No real dataset version, hash, row count, date range, security coverage or target distribution exists.

The synthetic fixture used for code tests is the Phase 3 build `fixture-dsv1`, content SHA-256 `958f041c…0a877`. This hash includes the source-code hash, so it changes whenever `src/` changes. It has 3 synthetic securities and covers origins 2021-06-01 to 2023-03-31. It is used with a **synthetic** split (train to 2022-10-31, validation 2022-11-01 to 2022-12-30, test from 2023-01-03) defined only in `scripts/phase4/mp4.py`. That split is not the project split.

## 5. Models implemented and omitted

| ID | Model | Status |
|---|---|---|
| C0 | Persistence | Implemented |
| C1 | Trailing mean w ∈ {5, 20, 60} | Implemented (reuses Phase 3 leakage-tested features) |
| C2 | Trailing median w ∈ {20, 60} | Implemented (reuses Phase 3 features) |
| C3 | EWMA spans {5, 20} | Implemented |
| C4 | HAR-inspired range/gap regression (not HAR-RV), median retransform, plus smearing variant | Implemented |
| E0 | Trailing frequency (252 prior labels) and Beta(1, 9) smoothed | Implemented |
| E1 | L2 logistic, 4 predeclared features | Implemented |
| GARCH | Optional comparator | **Omitted.** No validated mapping from return variance to `ln(H/L)` or `|ln(O/C_prev)|`. Needs an owner-approved disposition. |

Model cards: [docs/phase4/model_cards/](phase4/model_cards/README.md).

## 6. Evaluation protocol

Implemented in `src/marketpulse/baselines/evaluate.py`:

- Partitions are assigned by `target_session` from a split config, so all securities on a date share one partition.
- C4 and E1 are fitted only on allowed partitions: static (once on `train`), or expanding (only target sessions before each block).
- Validation and test are never used for fitting.
- Threshold-dependent event metrics use a validation-selected threshold and are reported as secondary.
- Head-to-head comparisons use common rows, with each model's coverage disclosed. Confidence intervals come from a stationary block bootstrap over dates on per-date paired MAE differences (mean block 20, 1,000 draws, seed 20261216).
- **D-017 is not applied** (UNRESOLVED).

**Real split boundaries: BLOCKED** (G07, G08).

## 7. Metrics

**BLOCKED** for RANGE_CONT, GAP_CONT, RANGE_EVENT and GAP_EVENT. No real metric exists.

The metric functions (MAE, RMSE, per-security, macro and pooled, relative MAE vs C0; Brier, log loss, PR-AUC, ROC-AUC with a one-class guard, prevalence and counts, reliability tables) are verified against hand-computed values. Fixture-run metric files exist under `data/processed/phase4_fixture/results/`. Every row is stamped `SYNTHETIC - NOT PERFORMANCE EVIDENCE`, and they are **deliberately not reproduced here**.

## 8. Coverage and exclusion reconciliation

The mechanism is verified on the fixture: for every task and model, forecasts plus reason-coded non-forecasts equal all eligible samples (`test_coverage_reconciles_with_views`). Real counts: BLOCKED.

## 9. Leakage, chronology and reproducibility tests (2026-12-16)

| Suite | Result |
|---|---|
| `tests/unit/test_phase4_metrics.py` | 7 passed |
| `tests/unit/test_phase4_baselines.py` | 12 passed |
| `tests/integration/test_phase4_fixture_run.py` | 6 passed |
| `tests/leakage/test_phase4_chronology.py` (test-period poisoning, fits unchanged, partitions, target not a predictor) | 8 passed |
| `tests/leakage/test_phase4_truncation.py` (forecasts at T identical with data after T removed) | 13 passed |
| Whole repository | **163 passed** (two consecutive runs) |

**Mutation check.** Each mutation ran in a fresh interpreter with the leakage suites:

| Mutation | Result |
|---|---|
| M1: one-session look-ahead in C3 | Detected (6 truncation tests fail) |
| M2: one-session look-ahead in the C4 regressors | Detected (3 tests fail) |
| M3: E1 and C4 fitted on all partitions, including test | Detected (fitted-parameter and event-forecast tests fail). C4's own partition guard also refused the leaky fit. |

A design gap was found and closed. The first chronology test only poisoned the test period, so it could not see a t+1 look-ahead for pre-test origins. The truncation suite was added because of that.

**Determinism.** A defect was found and fixed: `mae_macro` and the per-date paired means aggregated in hash-group order, so float summation order varied between runs. They now aggregate in sorted order. Two `mp4.py run --fixture` runs now give the identical content SHA-256 `b370f694…0c98`.

**Open issue.** One unreproduced "7 errors" run of the Phase 3 leakage module during preflight (1 in 28 runs). See the precheck report.

## 10. Known limitations and unresolved decisions

- Every real-data item is blocked by Phase 2 and Phase 3. D-000, D-014, D-017, D-034, D-015 (remaining boundaries), D-040 and D-041 are unresolved; GARCH needs a disposition.
- C4's ε rule can produce a very small ε for gaps (heavy log tail). Report ε sensitivity on real data.
- Pooled C4 and E1 ignore cross-security heterogeneity.
- Origin-bar finalisation by the cutoff is unverifiable for FNSPID.
- Work is uncommitted (owner choice). The source revision recorded in run manifests will not identify these files until they are committed.

## 11. Exact prerequisites for Phase 5

Phase 5 must not start until **Phase 4 is rerun as a GO on real data**. That requires:

1. Phase 2 GO, delivering the Phase 3 input contract.
2. A Phase 3 rerun on real inputs with an updated gate approving the `market_only` views.
3. Accepted decisions: D-000, D-014, D-034, D-015 (train, validation, calibration boundaries), D-017, D-040 (baseline config), D-041 (refit schedule), and the GARCH disposition.
4. The Phase 4 code committed, so the run revision identifies it. Then `python scripts/phase4/mp4.py run` on real data, with the real-data input wiring completed at that point (it currently exits 3 by design).
5. The real Phase 4 metrics, coverage and leakage results recorded in a revised gate decision.

**Stop.** Phase 5 was not started. No commit was made.
