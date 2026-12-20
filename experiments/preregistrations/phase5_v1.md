# Pre-registration: Phase 5 market-only ML, v1

**Written:** 2026-12-20, before any Phase 5 real-data fit · **Specification:** `docs/PHASE_5_SPECIFICATION.md` v1.1 (ACCEPTED by delegation, D-051) · **Config:** `configs/ml/phase5_v1.yaml`, SHA-256 `6c53b4601beccb743ee6b1700f7a65d7e1373a612be7eb2e4e05a3b3ddc95558`

This file is hashed into the test-access log at the unlock. Any change after the unlock creates `phase5_v2.md`; this version's results stay reported.

## 1. Data

| Item | Value |
|---|---|
| Universe | `mp-universe-liquid200-v2` (D-014v2), 413 issues, 2010–2023 |
| Phase 3 build | `data/processed/phase3_v2`, lineage content SHA-256 `49d0815103175edefa45fe91a06c3d94067aa242fea179867127fb0ddc1e5a44` |
| Split | `configs/splits/split_v1.yaml`, SHA-256 `21045f6e9e6716543c1fd3892bea092ece49b14d2e0ca88be003063cdc3c7b85` (FINAL, D-015). Train 2010-01-04 to 2018-12-28; validation 2019-01-02 to 2020-06-29; calibration 2020-07-01 to 2021-12-30 (**not used** in Phase 5); test 2022-01-03 to 2023-12-28 |
| Views | `market_only` for the four tasks. **No news field enters any Phase 5 design.** |
| Phase 4 references | `reports/phase4_v2/run_manifest.json`, content SHA-256 `bce2471f24df6d9ea890a297c7e3159444d843919d58d2721080baa8920adf46` (clean revision `70f9e13`) |

## 2. References (spec §4 rule: lowest validation primary loss, Phase 4 v2)

| Task | Primary reference | Validation loss | Also reported |
|---|---|---|---|
| RANGE_CONT | C3_ewma_5 | MAE 0.008923 | C4_har_inspired (co-reference, 0.008973); C0_persistence |
| GAP_CONT | C2_median_20 | MAE 0.006896 | C0_persistence |
| RANGE_EVENT | E1_logistic | Brier 0.068669 | E0_smoothed |
| GAP_EVENT | E1_logistic | Brier 0.121992 | E0_smoothed |
| q90, range and gap | Q0_trailing252_q90 (origin event threshold, k = 227 of 252) | — | — |

`mp5.py precheck` gate P5-G5 recomputes this ranking from the Phase 4 v2 CSVs and must agree.

## 3. Features

- **F1 (HAR subset):**
  - origin target value;
  - 5/20/60-session mean and median of range and gap;
  - EWMA-5/20 of the target series, recomputed point-in-time (C3 recursion);
  - `log_volume`, `volume_z_20`.
- **F2:**
  - all 62 Phase 3 market features;
  - the two EWMAs.
- **Event extras (both sets):** origin, mean-5, mean-20 and EWMA-5 values of the target series divided by the origin threshold, plus the threshold itself.
- **Rules:**
  - Imputation and scaling (M1) are fitted on fit rows only. LightGBM handles missing values natively.
  - `security_id` is never a feature.
  - No other feature search.

## 4. Models, search and seeds

- **M1 (NumPy):**
  - Continuous: ridge on ln(y + ε), with ε = the 1st percentile of positive fit-row targets, and the median retransform. λ ∈ {1e-4, 1e-3, 1e-2, 1e-1, 1}, on F1 and F2.
  - Events: L2 logistic with λ ∈ {1e-5, 1e-4, 1e-3, 1e-2}, on F1 and F2.
- **M2 (LightGBM 4.7.0) on F2:**
  - Objective `l1` for continuous tasks; `binary` with early stopping on Brier for events.
  - 12 configurations drawn with seed 20261217 from:
    - `num_leaves` 15–127 (log-uniform);
    - `learning_rate` 0.01–0.1 (log-uniform);
    - `min_data_in_leaf` 100–5000 (log-uniform);
    - `feature_fraction` 0.5–1.0;
    - `lambda_l2` 0–10.
  - At most 2,000 rounds, early stopping after 100 rounds on the fold's evaluation window.
  - Fixed settings: `max_bin` 255, `deterministic`, `force_row_wise`, 10 threads, seed 20261217.
  - The 12 draws (`g00`–`g11`) are fully determined by the seed and are listed by `marketpulse.ml.search.sample_configs`.
- **q90 (range, gap):**
  - LightGBM `quantile` with α = 0.9, using the task's best M2 configuration.
  - Rounds by early stopping (100) on the validation partition.
- **Not run:** XGBoost, random forest, C4b, the expanding schedule (spec §14).

## 5. Selection (no test access)

- **Folds:**
  - Y2015, Y2016, Y2017, Y2018: fit on train target sessions before 1 January of the year, minus a 1-session embargo; evaluate on train target sessions in that year.
  - VAL: fit on all of train, evaluate on validation.
- **Score:** the mean primary loss over the 5 folds (MAE for continuous tasks; Brier for events).
- **Tie-break:** the VAL-fold loss, then the configuration id.
- Exactly **one** model per task is primary: the lowest score among the best M1-F1, best M1-F2 and best M2-F2.
- **Final fit:**
  - Each family's best configuration is refitted on the full train partition. M2 uses the median fold best iteration as its number of rounds.
  - The final models predict validation, calibration and test.
- **Freeze (before the unlock):**
  - validation-only comparison with the references;
  - the D-046 precision rule;
  - regime cut-points frozen on train dates;
  - prediction hashes.

  All of these go to `reports/phase5/freeze.json`, which is committed.

## 6. Test evaluation (one joint unlock, D-052)

**Primary family:** 4 comparisons, primary ML vs primary reference, one per task, on common rows of the test partition.

1. Compute the per-date differential `d_t = mean_i [L_ref − L_ML]` (positive means ML is better), with L the absolute error for continuous tasks and the squared error for events.
2. Run Diebold–Mariano with a Newey–West HAC variance:
   - lag `floor(4·(n/100)^(2/9))`;
   - the HLN correction;
   - Student t with n − 1 df.
3. Compute a stationary block bootstrap 95% CI of mean `d_t`: mean block 20, 1,000 draws, seed 20261216.
4. Apply Holm across the 4 DM p-values at family-wise α = 0.05.
5. Equivalence: δ = 2% relative (D-017), TOST at α = 0.05 with the HAC standard error.
   - It is reported **only** where the D-046 precision rule computed at freeze says equivalence is attainable: the validation bootstrap 95% CI half-width, relative to the reference loss, must be at most δ.
   - Elsewhere the verdict cannot be "equivalent".
6. Verdict per task:
   - `improvement` if the Holm-adjusted p ≤ 0.05 and mean d > 0;
   - `worse` if the Holm-adjusted p ≤ 0.05 and mean d < 0;
   - otherwise `equivalent_within_delta` if TOST passes and equivalence is attainable;
   - otherwise `inconclusive`.
7. Report the relative improvement `mean(d_t) / mean(L_ref)` with its bootstrap CI.

**Secondary (exploratory, labelled; not in the Holm family):**

- the selected model vs the co-reference (C4) and context baselines (C0, E0);
- the non-selected candidates vs the primary reference (this gives F1 vs F2 and M1 vs M2);
- RMSE, log loss, PR-AUC and ROC-AUC;
- q90 vs Q0: pinball at τ = 0.9 with DM and bootstrap, coverage, mean width q90 − q50;
- per-regime (D-027 proxy) and per-year slices;
- per-security macro averages and the share of issues where ML is better;
- permutation importance on validation (association, not causation).

**Prohibited:**

- any choice informed by test results;
- using the calibration partition;
- claiming equivalence where D-046 says it is unattainable;
- suppressing unfavourable results.
