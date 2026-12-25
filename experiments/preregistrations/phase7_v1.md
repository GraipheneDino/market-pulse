# Pre-registration: Phase 7 reliability and robustness, v1

**Written:** 2026-12-20, while Phase 5 model selection was still running: before any Phase 5, 6 or 7 model output on real data existed, and before any calibrator was fitted · **Specification:** `docs/PHASE_7_SPECIFICATION.md` v1 (ACCEPTED by delegation, D-055) · **Config:** `configs/ml/phase7_v1.yaml`, SHA-256 `68eea1ac2c40faad24d443689a9836b93c486cc9ac86209cdfc2694eb9a5e8cf`

This file is hashed into the test-access log at the joint unlock (D-052). Any change after the unlock creates `phase7_v2.md`; this version's results stay reported.

## 1. Data and models

| Item | Value |
|---|---|
| Universe, build, split | As Phase 5: `mp-universe-liquid200-v2`; Phase 3 lineage `49d0815103175edefa45fe91a06c3d94067aa242fea179867127fb0ddc1e5a44`; `configs/splits/split_v1.yaml` SHA-256 `21045f6e9e6716543c1fd3892bea092ece49b14d2e0ca88be003063cdc3c7b85` |
| Event models | **Primary:** the Phase 5 selected model for RANGE_EVENT and GAP_EVENT (pre-registration `phase5_v1.md`, SHA-256 `e56b82698309138efd4f12e8e6d68c913eb388a2b8234c64ea5fad3efb3230be`). **Secondary:** Phase 6 `C_market_news` (pre-registration `phase6_v1.md`, SHA-256 `f48c4dbf2679beb417798e5e2fab9098a9e195d0f424197a27c954ae19f44536`) |
| q90 models | Phase 5 `M2_F2_q90` for RANGE_CONT and GAP_CONT. q50 is the Phase 5 selected model. The reference is Q0, the trailing-252 empirical q90 |
| Calibration partition | Target sessions 2020-07-01 to 2021-12-30. It is the only data used to fit calibrators and conformal offsets |
| Regimes | D-027 proxy. Tercile cut-points from `reports/phase5/freeze.json` (fitted on train dates). Contrast: high against low + mid |

The SHA-256s of the committed Phase 5 and Phase 6 freeze files, and their prediction hashes, are recorded in `reports/phase7/freeze.json`.

## 2. Freeze (before the unlock)

- **Static Platt** `y ~ a + b·logit(p)` and **isotonic** (PAV) calibrators per event model, fitted on calibration rows. Platt is the static arm of H5.
- **Split-conformal offset** per q90 model: the k-th smallest calibration score y − q90, k = ⌈(n + 1)·0.9⌉.
- **Diagnostics** on calibration (in-sample) and validation (backcast). These are listed in the specification §3.

## 3. Test evaluation (one joint unlock)

**Family H5** (Holm at α = 0.05 over 4 tests). The statistic is positive when the online method is better.

| ID | Online | Static | Statistic | Test |
|---|---|---|---|---|
| H5_RANGE_EVENT | Platt refitted every 21 origins on calibration rows + test outcomes with target ≤ origin | Static Platt | `mean_t [mean_i (p_static − y)² − mean_i (p_online − y)²]` | DM, Newey–West Bartlett HAC, lag `floor(4·(n/100)^(2/9))`, HLN, t with n − 1 df |
| H5_GAP_EVENT | Same | Same | Same | Same |
| H5_RANGE_CONT_q90 | ACI, α = 0.10, γ = 0.005, 252-session score window, calibration scores first | q90 + split-conformal offset | abs(cov_static − 0.9) − abs(cov_ACI − 0.9) over all test rows | Stationary bootstrap over target dates (mean block 20, 1,000 draws, seed 20261216); p = 2·min(P*(T ≤ 0), P*(T ≥ 0)) |
| H5_GAP_CONT_q90 | Same | Same | Same | Same |

**H5 verdicts:**

- `online better` if the Holm-adjusted p ≤ 0.05 and the statistic is > 0;
- `static better` if the Holm-adjusted p ≤ 0.05 and the statistic is < 0;
- otherwise `no difference detected`.

**Family H4** (Holm at α = 0.05 over 4 tests): for static-Platt test probabilities, the slope b and intercept a of `y ~ a + b·logit(p)`. Each is taken in the high regime minus the low and mid regimes, for RANGE_EVENT and GAP_EVENT. The test is a stationary bootstrap over target dates (same settings), with replicate weights equal to each date's resampling count.

**H4 verdicts:**

- `higher in the high-volatility regime` or `lower in the high-volatility regime` if the Holm-adjusted p ≤ 0.05;
- otherwise `no regime difference detected`.

**Secondary (exploratory, labelled):**

- every calibration method's test diagnostics, reliability tables, regime and year slices;
- rolling 63-session slope and intercept;
- Phase 6 C calibration;
- q90 coverage, width and pinball per regime and year;
- pinball DM for ACI vs static.

**Shift analysis (descriptive):**

- feature PSI and scaled W1 (63-session windows every 21 sessions, against 50,000 random train rows);
- target and prevalence drift by month;
- rolling error drift against the Phase 5 references;
- news-coverage drift by month;
- CUSUM (k = 0.5, h = 5) on the daily loss differential, standardised on validation and monitored over calibration + test.

## 4. Interpretation rules, fixed now

- **Calibration:** "Calibrated" may be claimed only with the test diagnostics. A good calibration slope does not imply good discrimination.
- **Coverage:** higher coverage alone is not better (PRD §10.5). Width is always reported next to coverage.
- **ACI caveat:** under temporal dependence, ACI gives only long-run average coverage. This caveat is printed with every interval result.
- **Regimes:** results are descriptive of the benchmark-free proxy (D-027), not of named crises.
- **No equivalence claims** in Phase 7.

## 5. Prohibited

- Fitting any calibrator or offset on validation or test rows.
- Changing the static arm, the online settings or the contrasts after this file is committed.
- Any choice informed by test results.
- Suppressing unfavourable results.
- Re-running the evaluation for a different outcome.
