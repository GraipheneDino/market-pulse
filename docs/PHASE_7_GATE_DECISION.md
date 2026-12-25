# Phase 7 gate decision: reliability and robustness (real data, universe v2)

**Date:** 2026-12-25 · **Specification:** [PHASE_7_SPECIFICATION.md](PHASE_7_SPECIFICATION.md) v1 (D-055) · **Pre-registration:** `experiments/preregistrations/phase7_v1.md`, SHA-256 `74ecc4af…` (commit `e401753`) · **Commands:** `python scripts/phase7/mp7.py precheck | freeze | evaluate`

## 1. Executive decision: **CONDITIONAL GO**

The calibration and interval layers were fitted on the calibration partition only (2020-07-01 to 2021-12-30), frozen, and evaluated once on 2022–2023 after the joint unlock. Both pre-registered hypothesis families are null after Holm.

**H5 (online vs static updating):**

- Online Platt is no better than static Platt (Brier).
- Adaptive conformal inference (ACI) is no better than static split-conformal (absolute coverage error).
- All four tests: "no difference detected".

**H4 (calibration differs in the high-volatility regime):**

- No regime difference survives Holm.
- The range-event slope and intercept have raw bootstrap p of 0.038 and 0.024, which Holm raises to 0.114 and 0.096.

Descriptive results that matter in practice:

- **Range events:** static Platt cuts test ECE from 0.042 to 0.013 and Brier from 0.0860 to 0.0837.
- **Gap events:** the uncalibrated model is already well calibrated (ECE 0.007). Static Platt makes it **worse** (ECE 0.021, Brier 0.0895 → 0.0900). The validation backcast had warned of this before the unlock.
- **Intervals:** ACI is closest to the nominal 90% coverage for both targets (0.902 range, 0.904 gap). Static conformal under-covers (0.888, 0.878) because the calibration partition was calmer than the test window.
- **Shift:** the test window is a different regime. There are no low-volatility sessions, range levels are about 41% above train, and range-event prevalence is 10.6% against 4.5% in calibration.

The decision is conditional because the inputs are conditional (Phase 2–6 conditions; survivorship; date-only news). The ACI and conformal guarantees also assume exchangeability, which daily panel data violate (§6).

## 2. Revisions, inputs and hashes

| Item | Value |
|---|---|
| Inputs | Frozen Phase 5 (`reports/phase5/freeze.json`) and Phase 6 (`reports/phase6/freeze.json`) predictions, hash-checked in `reports/phase7/freeze.json` |
| Config | `configs/ml/phase7_v1.yaml`, SHA-256 `68eea1ac…` |
| Precheck | `reports/phase7/precheck.json`: READY (P7-G1 … G6) |
| Freeze | `reports/phase7/freeze.json` (frozen 2026-12-25T10:55:45Z), clean revision `dbb49a9`, SHA-256 `3696f371…`; diagnostics `freeze_diagnostics_*.csv` |
| Joint unlock | `reports/phase5/test_access_log.jsonl`, phase 7 entry, 2026-12-25T10:56:13Z, revision `0d63990`, dirty false (commit `cbca4e9`) |
| Test evaluation | `reports/phase7/test/evaluate_manifest.json`, revision `38ccff0` (clean), code `897137aa…`; committed as `7c9030c` |

## 3. Methods (as pre-registered)

| Layer | Static arm (fitted on calibration, frozen) | Online arm (test-time updating, past outcomes only) |
|---|---|---|
| Event probabilities | Platt (primary) and isotonic, fitted on 68,993 range and 68,846 gap calibration rows (3,081 and 3,434 events) | Online Platt, refit every 21 origins on all outcomes known at the origin; 24 refits per task |
| q90 upper bound | Split-conformal offset on the score y − q̂90. k-th order statistic, k = ⌈(n+1)(1−α)⌉, α = 0.1. Offsets: −0.00328 (range), −0.00063 (gap) | ACI, γ = 0.005, 252-session score window, updated from outcomes known at each origin; 50 logged states per task in `test_results.json` |

**Tests:**

- **H5:** Brier differential (DM-HAC, t(499)) for events; absolute coverage error difference (stationary bootstrap) for q90. Holm over the four tests.
- **H4:** calibration slope and intercept in the high regime minus the other regimes, using static-Platt probabilities, stationary bootstrap (block 20, 1,000 draws). Holm over the four tests.
- No equivalence claims.

**Regimes** use the D-027 proxy, with cut-points 0.01737 and 0.02069 frozen on train. **The test window has no low-regime session** (87,092 high rows, 12,789 mid rows), so "other" means mid.

**Validation backcast (before the unlock;** `reports/phase7/freeze.json`**):**

- Range-event ECE fell from 0.050 to 0.032 with Platt.
- Gap-event ECE rose from 0.022 to 0.046 with Platt, and Brier from 0.1085 to 0.1099.
- q90 validation coverage:

| Target | Raw | Conformal | Q0 |
|---|---:|---:|---:|
| Range | 0.911 | 0.875 | 0.866 |
| Gap | 0.874 | 0.861 | 0.844 |

## 4. H5 and H4 results (test)

Source: `reports/phase7/test/primary_H4_H5.csv`. For H5, a positive difference means online is better.

| ID | Comparison | Estimate | 95% CI | Raw p | Holm p | Verdict |
|---|---|---:|---|---:|---:|---|
| H5_RANGE_EVENT | online vs static Platt, Brier | −0.000189 (−0.23%) | [−0.00079, +0.00054] | 0.529 | 1.0 | no difference detected |
| H5_GAP_EVENT | online vs static Platt, Brier | +0.000181 (+0.20%) | [−0.00022, +0.00063] | 0.418 | 1.0 | no difference detected |
| H5_RANGE_CONT_q90 | ACI vs static conformal, abs. coverage error | +0.0101 | [−0.0105, +0.0194] | 0.44 | 1.0 | no difference detected |
| H5_GAP_CONT_q90 | ACI vs static conformal, abs. coverage error | +0.0177 | [−0.0073, +0.0316] | 0.184 | 0.736 | no difference detected |
| H4_RANGE_EVENT_slope | high − mid, static Platt | +0.165 (0.918 vs 0.752) | [+0.013, +0.292] | 0.038 | 0.114 | no regime difference detected |
| H4_RANGE_EVENT_intercept | high − mid | +0.660 (+0.018 vs −0.642) | [+0.129, +1.135] | 0.024 | 0.096 | no regime difference detected |
| H4_GAP_EVENT_slope | high − mid | −0.014 (0.866 vs 0.880) | [−0.265, +0.225] | 0.978 | 0.978 | no regime difference detected |
| H4_GAP_EVENT_intercept | high − mid | +0.475 (+0.007 vs −0.468) | [−0.143, +1.155] | 0.154 | 0.308 | no regime difference detected |

**Reading H4:** the range-event point estimates say that in mid-volatility sessions the static-Platt probabilities are too high: the intercept is −0.64, with 4.8% prevalence. Calibration is close to ideal in high-volatility sessions. The family-wise test does not support a regime claim, so this remains a descriptive observation.

**Secondary pinball comparison (ACI vs static conformal):** the relative change is +0.10% for range (p 0.79) and +0.27% for gap (p 0.70), which is no difference.

## 5. Calibration and intervals (test; descriptive)

**Event probabilities** (`reports/phase7/test/calibration_metrics.csv`; base model = Phase 5 primary M2_F2):

| Task | Method | Brier | ECE (10 bins) | Slope | Intercept |
|---|---|---:|---:|---:|---:|
| RANGE_EVENT | uncalibrated | 0.08601 | 0.0422 | 1.033 | −0.391 |
| | **Platt static** | 0.08369 | 0.0126 | 0.917 | +0.003 |
| | isotonic static | 0.08390 | 0.0116 | 0.886 | −0.067 |
| | Platt online | 0.08388 | 0.0081 | 0.903 | −0.193 |
| GAP_EVENT | **uncalibrated** | 0.08946 | 0.0074 | 1.057 | +0.035 |
| | Platt static | 0.08997 | 0.0209 | 0.897 | +0.036 |
| | isotonic static | 0.08995 | 0.0204 | 0.878 | −0.010 |
| | Platt online | 0.08979 | 0.0107 | 0.916 | −0.094 |

- By year (`slices_events.csv`), static Platt is worst for gap events in 2022: ECE 0.044, slope 0.68.
- Over rolling 63-session windows (`calibration_drift.csv`), the static-Platt slope ranges over 0.56–0.94 for range events and 0.40–1.04 for gap events. Calibration is not stable within the test window.

**q90 upper bound** (`reports/phase7/test/interval_metrics.csv`; nominal coverage 0.90):

| Task | Method | Coverage | Abs. error | Mean width above q50 | Pinball τ=0.9 |
|---|---|---:|---:|---:|---:|
| RANGE_CONT | raw M2 q90 | 0.920 | 0.020 | 0.0190 | 0.002850 |
| | static conformal | 0.888 | 0.012 | 0.0158 | 0.002835 |
| | **ACI** | **0.902** | **0.002** | 0.0172 | 0.002832 |
| | Q0 trailing-252 | 0.894 | 0.006 | 0.0202 | 0.003263 |
| GAP_CONT | raw M2 q90 | 0.890 | 0.010 | 0.0111 | 0.002093 |
| | static conformal | 0.878 | 0.022 | 0.0105 | 0.002102 |
| | **ACI** | **0.904** | **0.004** | 0.0122 | 0.002097 |
| | Q0 trailing-252 | 0.894 | 0.006 | 0.0122 | 0.002245 |

Coverage by slice (`slices_intervals.csv`):

| Bound | 2022 | 2023 |
|---|---:|---:|
| Q0, range | 0.840 | 0.949 |
| Q0, gap | 0.842 | 0.947 |
| ACI, range | 0.900 | 0.904 |
| ACI, gap | 0.888 | 0.920 |

- Q0 under-covers in volatile 2022 and over-covers in calmer 2023. The model-based bounds are much steadier.
- In the mid regime, Q0 over-covers range at 0.952.

## 6. Distribution shift (descriptive; research plan §10)

| Signal | Finding | Source |
|---|---|---|
| Target level | Mean `ln(H/L)`: train 0.0223, calibration 0.0267, test 0.0315 (+41% vs train). Mean gap: 0.0088, 0.0074, 0.0091. | `target_drift.csv` |
| Event prevalence | Range events: train 10.5%, validation 13.3%, calibration 4.5%, test 10.6%. Gap: 10.5%, 15.5%, 5.0%, 10.6%. The calibrators were fitted on the calmest partition. | `target_drift.csv` |
| Feature drift (PSI vs train, rolling windows) | Largest: `n_valid_sessions`, mean PSI 3.4. This is mechanical, since the history count grows with time. Next come the long-window range levels (`range_log_median_60`, `_252`, `range_log_mean_60`, `_252`, `range_log_p90_60`), with mean PSI 1.39–1.55: a level shift, consistent with the target drift. | `feature_drift_top.csv`, `feature_drift.csv` |
| Error drift / CUSUM (k 0.5, h 5; ML vs reference loss differential, standardised on validation) | RANGE_CONT: 1 alarm (2022-05-12, down; the ML advantage fell below its validation level). RANGE_EVENT: 6 alarms, all up (2021-12-02 to 2022-05-10; ML moved from worse than E1 on validation towards parity). GAP tasks: no alarms. | `test_results.json` (cusum), `error_drift.csv` |
| News coverage | The share of rows with a 1-session news day rises from 21% (2010) to 65% (2023), with a dip in 2021 (44%). Mean articles per row: 0.38 → 2.60. | `news_coverage_drift.csv` |

**Exchangeability caveat** (`test_results.json`): split-conformal and ACI guarantees assume exchangeable scores. Daily panel data are serially dependent and cross-sectionally correlated, so ACI gives only long-run average coverage bounds (research plan §8). The static conformal arm's shortfall (0.878–0.888) is the expected failure under this shift.

## 7. Conditions and limitations

1. **Regime coverage.** There is no low-regime test session, and the 2-year test window covers one rate-shock cycle. The H4 contrast is high vs mid only.
2. **Calibration partition.** 2020-07 to 2021-12 was a low-event period. A static calibrator fitted there under-predicts in volatile test months. The online arms adapt, but H5 finds no significant difference.
3. **H5 power.** A null result is not evidence of equivalence: no equivalence was pre-registered for Phase 7.
4. **Inputs** as in Phases 5 and 6: survivorship, unverified bar finalisation, the non-commercial FNSPID licence.
5. Any further change, for example choosing "no calibration" for gap events or ACI as the default bound, is a new experiment (`phase7_v2`). It would need untouched data; the 2022–2023 window is spent.

## 8. Decision

**CONDITIONAL GO.** Practical guidance:

- For range events, use **static Platt** probabilities.
- For gap events, the **uncalibrated** M2 probabilities are better calibrated on both validation and test. This is a descriptive observation; any change of default is a `v2` decision.
- For risk bounds, **ACI** gives coverage closest to nominal, but it is not significantly better than static conformal under H5.

Neither hypothesis family supports a confirmatory claim.
