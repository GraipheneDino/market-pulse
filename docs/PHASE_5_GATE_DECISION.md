# Phase 5 gate decision: market-only machine learning (real data, universe v2)

**Date:** 2026-12-25 · **Specification:** [PHASE_5_SPECIFICATION.md](PHASE_5_SPECIFICATION.md) v1.1 (D-051) · **Pre-registration:** `experiments/preregistrations/phase5_v1.md`, SHA-256 `e56b8269…` (commit `d6fcfaa`) · **Commands:** `python scripts/phase5/mp5.py precheck | select | fit | freeze | evaluate`

## 1. Executive decision: **CONDITIONAL GO**

The pre-registered protocol ran end to end on real data:

- precheck → selection on rolling-origin folds → final fit on train → freeze on validation → one test evaluation after the joint unlock (D-052).
- No test row was read before the unlock. Each stage ran on a clean, recorded revision.

On the 2022–2023 test window, the selected LightGBM model (M2_F2) **beats its pre-registered reference on three of the four tasks**. The fourth task, range-event probability, is **inconclusive**.

Two negative results are part of the outcome:

- For range size, the ML model **loses to the HAR-inspired baseline C4** by 1.9%. C4 was not the primary reference, because C3 EWMA-5 had the lower validation loss.
- For range events, the ridge-logistic models (M1) have a lower test Brier score than the selected M2.

The decision is conditional because the inputs are conditional:

- Phase 2 and Phase 3 are CONDITIONAL GO;
- there is survivorship bias in the universe;
- bar finalisation is unverified;
- FNSPID prices are used under non-commercial terms.

**Scope:** large, liquid US operating companies (universe v2, `mp-universe-liquid200-v2`), FNSPID daily bars 2010–2023. This is historical research only. It is not a live forecast and not trading advice.

## 2. Revisions, inputs and hashes

| Item | Value |
|---|---|
| Phase 3 input | `data/processed/phase3_v2`, lineage `49d08151…` |
| Phase 4 references | `reports/phase4_v2/`, run content `bce2471f…` ([PHASE_4_V2_GATE_NOTE.md](PHASE_4_V2_GATE_NOTE.md)) |
| Config | `configs/ml/phase5_v1.yaml`, SHA-256 `6c53b460…` |
| Split | `configs/splits/split_v1.yaml`, SHA-256 `21045f6e…` (D-015) |
| Selection | `reports/phase5/select_manifest.json`, clean revision `6cd3f9c`, 3,944.8 s |
| Final fit | `reports/phase5/fit_manifest.json`, clean revision `cac02b0` |
| Freeze | `reports/phase5/freeze.json` (frozen 2026-12-25T10:51:50Z), SHA-256 `ae57ed01…`; prediction hashes recorded per task |
| Joint unlock | `reports/phase5/test_access_log.jsonl`, 2026-12-25T10:56:13Z, revision `0d63990`, dirty false; committed as `cbca4e9` |
| Test evaluation | `reports/phase5/test/evaluate_manifest.json`, revision `cbca4e9` (clean), code `897137aa…`; committed as `e0090d4` |
| Correction (§7) | `reports/phase5/test/corrections/q90_correction_manifest.json`, revision `0ce34a6` (clean), D-057 |
| Environment | Python 3.11.9, polars 2.2.0, numpy 2.4.6, LightGBM 4.7.0 (D-049) |

## 3. What was compared

| Item | Content |
|---|---|
| Tasks | RANGE_CONT `ln(H/L)`, GAP_CONT `|ln(O/C_prev)|`, RANGE_EVENT and GAP_EVENT (exceeds the issue's trailing-252 90th percentile). Each is fitted and scored separately. |
| Candidates | M1 ridge (continuous; log target) or L2 logistic (events), NumPy. M2 LightGBM. Feature sets F1 (17 compact features) and F2 (full market set). |
| Selection | Lowest median loss over rolling-origin folds plus the VAL fold. No test rows. Result: **M2_F2 for all four tasks**. |
| Primary references (Phase 4 v2, chosen on validation) | RANGE_CONT: C3 EWMA-5. GAP_CONT: C2 median-20. Events: E1 logistic. |
| Loss | MAE (continuous); Brier (events) |
| Inference (D-016) | Per-date loss differential averaged across issues. Diebold–Mariano with Newey–West HAC (lag 5), HLN correction, t(499). Stationary block bootstrap (block 20, 1,000 draws, seed 20261216). Holm over the four primary tests at α = 0.05. |
| Equivalence (D-017, D-046) | δ = 2%, claimed only where the validation 95% CI half-width is ≤ δ. Half-widths: RANGE_CONT 8.2%, GAP_CONT 2.7%, RANGE_EVENT 5.9%, GAP_EVENT 12.4%. **Equivalence was unattainable for every Phase 5 task**, so only difference verdicts are reported. |

Test window: target sessions 2022-01-03 to 2023-12-28. There are 99,881 forecast rows on 500 dates and 242 issues, and every model is scored on the same rows.

## 4. Primary results (test, after the unlock)

Source: `reports/phase5/test/primary_comparisons.csv`. Relative improvement = (reference loss − model loss) / reference loss; positive means the ML model is better.

| Task | ML loss | Reference | Reference loss | Rel. improvement | 95% CI | Holm p | Verdict |
|---|---:|---|---:|---:|---|---:|---|
| RANGE_CONT | 0.009281 | C3 EWMA-5 | 0.009625 | **+3.58%** | [+1.97, +5.01] | 1.4e-5 | improvement |
| GAP_CONT | 0.005909 | C2 median-20 | 0.006092 | **+2.99%** | [+2.14, +3.87] | 2.2e-9 | improvement |
| RANGE_EVENT | 0.086005 | E1 logistic | 0.084486 | −1.79% | [−4.40, +1.40] | 0.193 | inconclusive |
| GAP_EVENT | 0.089455 | E1 logistic | 0.092997 | **+3.81%** | [+2.09, +6.03] | 2.4e-4 | improvement |

How validation compares with test (`reports/phase5/freeze.json`):

- Validation favoured the ML model on the gap tasks (+4.18%, +11.17%) and went against it on the range tasks (−0.68%, −4.68%).
- On test, range size improved (+3.58%) and range events stayed slightly negative.
- 2020 (COVID) falls inside validation and not inside test.

## 5. Secondary results (test; no multiplicity correction; descriptive)

Source: `reports/phase5/test/secondary_comparisons.csv`.

| Task | Comparison | Rel. improvement | 95% CI | DM p |
|---|---|---:|---|---:|
| RANGE_CONT | M2_F2 vs **C4 HAR-inspired** | **−1.86%** | [−2.77, −0.93] | 4.6e-5 |
| RANGE_CONT | M2_F2 vs C0 persistence | +20.9% | [+18.6, +23.4] | <1e-15 |
| RANGE_CONT | M1_F1 / M1_F2 vs C3 | −31.8% / −31.5% | — | <1e-14 |
| GAP_CONT | M2_F2 vs C0 persistence | +30.0% | [+26.5, +33.7] | <1e-15 |
| GAP_CONT | M1_F1 / M1_F2 vs C2 | −5.8% / −6.1% | — | <1e-8 |
| RANGE_EVENT | M2_F2 vs E0 smoothed | +10.7% | [+3.5, +19.7] | 0.0014 |
| RANGE_EVENT | M1_F1 / M1_F2 vs E1 | +0.41% / +0.44% | [−0.20, +1.06] / [−1.51, +2.92] | 0.25 / 0.68 |
| GAP_EVENT | M2_F2 vs E0 smoothed | +6.2% | [+3.3, +9.6] | 1.4e-5 |
| GAP_EVENT | M1_F1 / M1_F2 vs E1 | +0.03% / +0.96% | — | 0.96 / 0.29 |

How to read these:

- **The best range-size forecaster on test is C4 HAR-inspired** (MAE 0.009112, versus 0.009281 for ML and 0.009625 for C3). Phase 4 had already reported C4 as best on test. The pre-registered rule chose C3 as the primary reference because it had the lower validation loss. Both facts are reported: ML beats the pre-registered reference, but it does not beat the strongest linear baseline on test.
- **Range events:** the logistic M1 models have a lower test Brier than M2_F2 (0.08412–0.08414 vs 0.08601). Their ROC-AUC is about equal (0.765–0.767 vs 0.767). The selection on folds preferred M2; test does not confirm that preference.
- **The M1 GAP_CONT results are numerically unstable** in selection (fold Y2017 loss 1e82–1e291; D-056). The selection rule was not affected, because M2 had the lowest VAL-fold loss as well.

Discrimination of the selected event models (`test_metrics.csv`):

| Task | PR-AUC, M2 | PR-AUC, E1 | ROC-AUC, M2 | ROC-AUC, E1 | Prevalence |
|---|---:|---:|---:|---:|---:|
| RANGE_EVENT | 0.317 | 0.305 | 0.767 | 0.763 | 10.6% |
| GAP_EVENT | 0.215 | 0.162 | 0.708 | 0.635 | 10.6% |

## 6. Slices (test; descriptive)

Source: `reports/phase5/test/slices.csv`. Regimes are the D-027 proxy: terciles of the cross-sectional median of `range_log_mean_20`, with cut-points 0.01737 and 0.02069 frozen on train.

**No test session falls in the low regime.** 87,092 rows are high and 12,789 are mid. This reflects 2022–2023 being more volatile than 2010–2018.

| Task | High | Mid | 2022 | 2023 |
|---|---:|---:|---:|---:|
| RANGE_CONT | +3.59% | +3.46% | +3.36% | +3.88% |
| GAP_CONT | +2.97% | +3.26% | +3.12% | +2.80% |
| RANGE_EVENT | −1.57% | −4.90% | −0.14% | −6.24% |
| GAP_EVENT | +3.73% | +4.94% | +3.76% | +3.92% |

The continuous and gap-event gains are stable across years and regimes. The range-event shortfall is concentrated in 2023, when range-event prevalence is 5.1% (versus 16.0% in 2022; `reports/phase7/test/slices_events.csv`).

## 7. q90 upper quantile (secondary) and the D-057 correction

The evaluator's `q90.csv` compared Q0 with itself. The selector matched every name ending in `_q90`, and `Q0_trailing252_q90` matches too. The file is kept unchanged. The pre-registered comparison was recomputed with the fixed selector as a labelled post-unlock correction. It uses the frozen predictions (hash-checked), and no model, prediction or primary result changed. See D-057 and `reports/phase5/test/corrections/q90_corrected.csv`.

| Task | Pinball τ=0.9, M2_F2_q90 | Pinball τ=0.9, Q0 trailing-252 | Rel. improvement | 95% CI | DM p | Coverage M2 / Q0 (target 0.90) | Mean width q90 − q50 |
|---|---:|---:|---:|---|---:|---|---:|
| RANGE_CONT | 0.002850 | 0.003263 | +12.6% | [+7.2, +19.1] | 2.5e-7 | 0.920 / 0.894 | 0.0190 |
| GAP_CONT | 0.002093 | 0.002245 | +6.8% | [+4.0, +9.5] | 2.3e-8 | 0.890 / 0.894 | 0.0111 |

These point losses match `reports/phase5/test/test_metrics.csv`, which the defect did not affect. Calibrated intervals are evaluated in Phase 7.

## 8. Feature association (validation only)

Permutation importance on validation rows (`reports/phase5/permutation_importance.csv`) measures association, not causation. The largest loss increases come from:

- **RANGE_CONT:** `ewma_5`, then `intraday_log_range`.
- **GAP_CONT:** `gap_abs_log_median_20`, `ewma_20` and `intraday_log_range`.
- **RANGE_EVENT:** the relative EWMA-5 and mean-20 features (`r_ewma5_rel`, `r_mean20_rel`).
- **GAP_EVENT:** `g_mean20_rel` and `intraday_log_range`.

## 9. Validity checks

- **Label firewall:** before the unlock, `load_view(reveal_test=False)` nulls every test label. The joint unlock is logged once (D-052), and the evaluate stage refuses to run without it (`tests/integration/test_phase5_fixture.py`).
- **Leakage:** `tests/leakage/test_phase5_leakage.py` covers fold isolation, truncation invariance and a look-ahead mutation. The real Phase 3 v2 leakage check is 24 / 24 identical (`reports/phase3_v2/real_leakage_check.json`).
- **Determinism:** fixture runs are byte-identical, and the predictions match the frozen hashes at evaluation time.
- **Chronology:** the partitions are chronological (D-015). Regime cut-points are fitted on train only.

## 10. Conditions and limitations

1. **Survivorship.** Universe v2 is drawn from issues present in FNSPID that SEC lists do not exclude. It is less biased than v1 (D-014v2), but delisted firms remain under-represented.
2. **Bars.** FNSPID daily bars; bar finalisation and corporate-action adjustment are not independently verified (Phase 2 §6 and §8).
3. **Regime coverage.** The test window has no low-volatility sessions, so the regime slices compare high with mid only.
4. **Licence.** FNSPID is used under non-commercial research terms only.
5. **M1 instability** on GAP_CONT (D-056). Any `phase5_v2` should bound the linear predictor.
6. Any further change, such as using C4 as the primary reference or retuning, is a new experiment (`phase5_v2`) and needs fresh, untouched data. The 2022–2023 test window is now spent.

## 11. Decision

**CONDITIONAL GO.** The Phase 5 primary model (M2_F2) is frozen and serves as model A for Phase 6 and as the base model for Phase 7. The claim it supports is narrow:

- A gradient-boosted market-only model improves on the strongest validation-selected statistical baselines for gap size (+3.0%), range size (+3.6%) and gap-event probability (+3.8%) on 2022–2023.
- It does not beat C4 on range size or E1 on range events.
