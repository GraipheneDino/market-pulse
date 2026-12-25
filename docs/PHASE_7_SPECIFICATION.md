# Phase 7 specification: reliability and robustness (v1)

**Status:** ACCEPTED 2026-12-20 by delegation (D-055; owner, 2026-12-20: "Decide by delegation").
**Inputs:** the frozen Phase 5 and Phase 6 outputs, the Phase 3 v2 build.
**Config:** [configs/ml/phase7_v1.yaml](../configs/ml/phase7_v1.yaml).
**Runner:** [scripts/phase7/mp7.py](../scripts/phase7/mp7.py) with [src/marketpulse/ml/phase7.py](../src/marketpulse/ml/phase7.py).
**Pre-registration:** [experiments/preregistrations/phase7_v1.md](../experiments/preregistrations/phase7_v1.md).

## 1. Questions

- **H4 (research plan §8):** is probability calibration regime-dependent? The pre-declared contrast is the high-volatility tercile against the other two (D-027 proxy).
- **H5:** does online recalibration beat a static calibrator fitted once?
  - For events: online Platt against static Platt, scored by Brier.
  - For q90: adaptive conformal inference (ACI) against a static split-conformal adjustment, scored by absolute coverage error.
- **Descriptive:**
  - reliability: ECE, slope and intercept, Brier decomposition, equal-mass reliability tables;
  - q90 coverage, width and pinball, per regime and per year;
  - the shift analysis of research plan §10.
- **Claims (research plan §13):**
  - "calibrated" needs these diagnostics on test;
  - "robust" needs §10 across regimes;
  - conformal guarantees assume exchangeability. Under temporal dependence, ACI gives only long-run average coverage, and every report says so.

## 2. Models and partitions

| Item | Source |
|---|---|
| Event models | **Primary:** the Phase 5 selected model for RANGE_EVENT and GAP_EVENT. **Secondary:** Phase 6 configuration C (market + news) |
| q90 | The Phase 5 `M2_F2_q90` model (best M2 configuration, quantile objective α = 0.9). q50 is the Phase 5 selected model. The reference is Q0, the trailing-252 empirical q90 |
| Fitting partition | **Calibration**, 2020-07-01 to 2021-12-30 (D-015, D-028). Fit isolation is asserted |
| Backcast diagnostics | Validation (out-of-sample for the calibrators, earlier in time) |
| Evaluation | Test, after the joint unlock (D-052) |
| Regimes | Tercile cut-points frozen on train dates at the Phase 5 freeze |

## 3. Freeze (no test labels)

1. **Static calibrators per event model:** Platt (`y ~ a + b·logit p`) and isotonic (pool-adjacent-violators), fitted on calibration rows.
   - Platt is the pre-declared static arm of H5. Isotonic is secondary.
   - The D-028 check (at least 200 events) is recorded.
2. **Split-conformal offset per q90 model:** c is the k-th smallest calibration score s = y − q90, with k = ⌈(n + 1)(1 − α)⌉ and α = 0.10. The static bound is q90 + c.
3. **Diagnostics** on calibration (in-sample for the calibrators) and validation (backcast):
   - for events: Brier, log loss, ECE with 10 equal-mass bins (15 as a sensitivity), slope and intercept, calibration-in-the-large, Brier decomposition;
   - for q90: coverage, abs(coverage − 0.9), mean width against q50, pinball at τ = 0.9.
4. **`reports/phase7/freeze.json`** holds:
   - the calibrator parameters and offsets;
   - the online settings;
   - the regime cut-points;
   - the Phase 5 and Phase 6 prediction hashes and freeze SHA-256s;
   - the config and pre-registration SHA-256s.

   It is committed before the joint unlock.

## 4. Online methods (evaluation only, strictly online)

- **Online Platt (D-028):**
  - the first fit uses the calibration rows;
  - it refits every 21 distinct origin sessions;
  - each refit uses calibration rows plus test rows whose target session is at most the origin (an expanding window).
- **ACI** (Gibbs and Candès 2021):
  - α = 0.10, γ = 0.005;
  - scores s = y − q90 with target session at most the origin, within the last 252 distinct target sessions, calibration scores first;
  - α_t is updated after each origin's outcomes are known.

## 5. Test evaluation (single joint unlock, D-052)

**Family H5** (Holm at α = 0.05 over 4 tests):

| ID | Comparison | Statistic (positive = online better) | Test |
|---|---|---|---|
| H5_RANGE_EVENT | Online vs static Platt | `d_t = mean_i (L_static − L_online)`, L = Brier | DM-HAC as D-016 (Newey–West Bartlett, HLN, t with n − 1 df) |
| H5_GAP_EVENT | Same | Same | Same |
| H5_RANGE_CONT_q90 | ACI vs static conformal | abs(cov_static − 0.9) − abs(cov_ACI − 0.9) | Stationary bootstrap over dates (block 20, 1,000 draws, seed 20261216), percentile p-value |
| H5_GAP_CONT_q90 | Same | Same | Same |

Verdicts: `online better`, `static better` or `no difference detected`.

**Family H4** (Holm at α = 0.05 over 4 tests): the slope and the intercept of `y ~ a + b·logit(p)` for static-Platt probabilities. Each is the high regime minus the low and mid regimes, for RANGE_EVENT and GAP_EVENT, tested by a stationary bootstrap over dates. Verdicts: `higher in the high-volatility regime`, `lower in the high-volatility regime` or `no regime difference detected`.

**Secondary (exploratory, labelled):**

- uncalibrated, static Platt, static isotonic and online Platt on test, with every diagnostic;
- reliability tables (10 equal-mass bins);
- per-regime and per-year slices;
- rolling 63-session slope and intercept (calibration drift);
- Phase 6 C calibrated the same way;
- q90 methods (raw, static conformal, ACI, Q0): coverage, width and pinball per regime and per year;
- DM on pinball at τ = 0.9 (ACI vs static).

**Shift analysis (descriptive, research plan §10):**

| Analysis | Method |
|---|---|
| Feature drift | PSI (10 bins at train deciles) and W1 scaled by the train SD, per market feature. Windows of 63 sessions every 21 sessions after train, against 50,000 random train rows. Features ranked by mean test PSI |
| Target drift | Monthly mean, median and q90 of each target; monthly event prevalence |
| Error drift | Rolling 63-session mean loss of the Phase 5 primary model and its primary reference (C3 EWMA-5, C2 median-20, E1), sampled at month ends |
| Calibration drift | Rolling 63-session slope and intercept |
| News coverage drift | Monthly observed-coverage share, mean articles and publishers per issue-day, news-day share. This separates source drift from market drift |
| Change detection | CUSUM (k = 0.5, h = 5) on the daily loss differential (reference − ML), standardised by its validation mean and SD, over calibration + test. Alarms are descriptive |

## 6. Entry gates (`mp7.py precheck`)

| Gate | Requirement |
|---|---|
| P7-G1 | Phase 5 and Phase 6 frozen and committed |
| P7-G2 | D-027, D-028 and D-052 ACCEPTED |
| P7-G3 | Clean source revision |
| P7-G4 | Phase 5 and Phase 6 predictions identical to their frozen hashes |
| P7-G5 | Pre-registration committed |
| P7-G6 | No unlock logged yet for this pre-registration (waived only by `evaluate`, which needs the logged entry) |

## 7. Outputs

| Path | Content |
|---|---|
| `reports/phase7/freeze.json` | §3 |
| `reports/phase7/freeze_diagnostics_{events,intervals}.csv` | Calibration and validation diagnostics |
| `reports/phase7/test/primary_H4_H5.csv` | Both families with Holm-adjusted p-values and verdicts |
| `reports/phase7/test/*.csv` | Calibration metrics, reliability, slices, calibration drift, interval metrics, feature, target, error and news-coverage drift |
| `reports/phase7/test/test_results.json` | Families, CUSUM, online refit and ACI logs, the exchangeability caveat |
| `reports/phase7/test/evaluate_manifest.json` | Revision, code version, unlock entry, output hashes |

**Gate (checklist):** the reliability report is separate from the error report (PRD §15 Phase 7).

## 8. Amendments relative to the research plan

1. **Static arm of H5 is Platt**, pre-declared. Isotonic is secondary.
2. **The q90 static arm** is a split-conformal offset fitted on the calibration partition.
3. **H5 for q90 uses a bootstrap test** on the absolute coverage error difference. Coverage error is not a per-row loss, so DM does not apply; pinball DM is secondary.
4. **H4 is a Holm family** of four bootstrap tests.
5. **No equivalence claims** in Phase 7.
6. **Regimes use the benchmark-free proxy** (D-027 amended; D-026 is open).
7. **Error drift** is measured against the Phase 5 primary references.
8. **The feature-drift reference** is 50,000 random train rows, for runtime.
9. **Joint unlock** with Phases 5 and 6 (D-052).
