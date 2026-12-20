# Pre-registration: Phase 6 news value (configurations A / B / C), v1

**Written:** 2026-12-20, while Phase 5 model selection was still running: before the Phase 5 primary models were known, and before any Phase 6 fit on real data · **Specification:** `docs/PHASE_6_SPECIFICATION.md` v1 (ACCEPTED by delegation, D-053) · **Config:** `configs/ml/phase6_v1.yaml`, SHA-256 `90b90d5160f1e2198878d3dea8b5ee25e7ab55a695f34a69bb0e9600aa3d10ae`

This file is hashed into the test-access log at the joint unlock (D-052). Any change after the unlock creates `phase6_v2.md`; this version's results stay reported.

## 1. Data

| Item | Value |
|---|---|
| Universe | `mp-universe-liquid200-v2`, 413 issues, 2010–2023 |
| Phase 3 build | `data/processed/phase3_v2`, lineage content SHA-256 `49d0815103175edefa45fe91a06c3d94067aa242fea179867127fb0ddc1e5a44` |
| News features | `features/news_date_only_lagged.parquet` in that build, logical hash `5ffd68053ff7d9d02fe23a0c942af7686f8607ce15a32ead5b61846404443cd7`. Variant `date_only_lagged` only (D-039) |
| Split | `configs/splits/split_v1.yaml`, SHA-256 `21045f6e9e6716543c1fd3892bea092ece49b14d2e0ca88be003063cdc3c7b85` (FINAL, D-015). Fit on train only. The calibration partition is not used in Phase 6 |
| Phase 5 | Config `configs/ml/phase5_v1.yaml` (SHA-256 `6c53b4601beccb743ee6b1700f7a65d7e1373a612be7eb2e4e05a3b3ddc95558`), pre-registration `phase5_v1.md` (SHA-256 `e56b82698309138efd4f12e8e6d68c913eb388a2b8234c64ea5fad3efb3230be`). The SHA-256 of the committed Phase 5 freeze file is recorded in `reports/phase6/freeze.json` |
| Rows | Per task, exactly the Phase 5 rows. A, B and C are scored on identical rows |

## 2. Configurations

**A, market only.** The Phase 5 primary model for the task, as selected by the Phase 5 rule. Its predictions are the frozen Phase 5 predictions. A refit with the Phase 5 final settings checks determinism; the result is reported in `reports/phase6/fit.json`.

**B, news + calendar.** The 13 N1 features plus `cal_target_dow`, `cal_target_month`, `cal_target_early_close` and `cal_hours_cutoff_to_open`. No price history and no `security_id`.

**C, market + news.** A's feature set plus the 13 N1 features.

The 13 N1 features:

- `news_dlag_{count,dupgroups,publishers}_{1,5,20}` (9 features);
- `news_dlag_hours_since_last_20`;
- `news_dlag_activity_ratio_20`;
- `news_has_1 = 1[dupgroups_1 > 0]`;
- `news_has_5 = 1[dupgroups_5 > 0]`.

The has-news indicators are null where coverage is missing.

**Learner.** B and C use A's family, hyperparameters, number of rounds and seed (20261217), fitted on the full train partition. Nothing is searched in Phase 6.

**Not run:** N2 sentiment (FinBERT blocked; D-023, D-050), N3 embeddings, near-duplicate detection (D-030), the 95th-percentile and 60-session thresholds.

## 3. Freeze (validation only, before the unlock)

`reports/phase6/freeze.json` holds:

- C vs A and B vs A on validation: losses, relative improvement, and the bootstrap 95% CI (mean block 20, 1,000 draws, seed 20261216);
- the D-046 precision rule for C vs A. Equivalence is attainable only if the validation CI half-width, relative to A's loss, is at most δ = 2%;
- prediction hashes, and the SHA-256 of the config, this file and the Phase 5 freeze.

It is committed before `scripts/research/unlock_test.py` runs.

## 4. Test evaluation (one joint unlock, D-052)

**Primary family:** 4 comparisons, C vs A, on common test rows.

| ID | Task | Loss L |
|---|---|---|
| P1 | RANGE_CONT | 0.5·abs(y − q50) |
| P2 | GAP_CONT | 0.5·abs(y − q50) |
| P3 | RANGE_EVENT | (p − y)² |
| P4 | GAP_EVENT | (p − y)² |

1. `d_t = mean_i [L_A − L_C]` per target session. Positive means news helps.
2. Diebold–Mariano on `{d_t}`: Newey–West Bartlett HAC variance, lag `floor(4·(n/100)^(2/9))`, HLN correction, Student t with n − 1 df.
3. Stationary block bootstrap 95% CI of mean `d_t`: mean block 20, 1,000 draws, seed 20261216.
4. Holm across the four DM p-values at family-wise α = 0.05 (this family only).
5. TOST at δ = 2% relative, with the HAC standard error. It is reported only where step 3 of the freeze declared equivalence attainable.
6. **Verdict:**
   - `improvement` if the Holm-adjusted p ≤ 0.05 and mean d > 0;
   - `worse` if the Holm-adjusted p ≤ 0.05 and mean d < 0;
   - otherwise `equivalent_within_delta` if TOST passes and equivalence is attainable;
   - otherwise `inconclusive`.
7. The relative improvement `mean(d_t) / mean(L_A)` with its bootstrap CI.

**H3 (descriptive, not in the Holm family):**

- per common date, `rel_t = d_t^range / mean(L_A^range) − d_t^gap / mean(L_A^gap)`, from P1 and P2;
- its mean and stationary bootstrap 95% CI (same settings).

**Secondary (exploratory, labelled):**

- B vs A (DM and bootstrap, no Holm, no TOST);
- C vs A on test rows with `news_has_1 = 1`;
- per-regime slices (D-027 proxy, the cut-points frozen in Phase 5) and per-year slices;
- RMSE (continuous); log loss, PR-AUC, ROC-AUC and prevalence (events);
- for events, precision, recall and F1 at the max-F1 threshold chosen on validation for each configuration;
- the share of test rows on a news day.

## 5. Interpretation rules, fixed now

- Results are about **date-only lagged FNSPID activity**. They do not cover timely or verified-time news, sentiment, or any other source.
- An `inconclusive` verdict is not evidence of no effect. `equivalent_within_delta` is allowed only under D-046.
- Range and gap are reported separately, as are continuous and event tasks. No pooled "news value" number.
- No causal language. Permutation importances, if reported, are associations.

## 6. Prohibited

- Any choice informed by test results.
- Any extra Phase 6 configuration or search after this file is committed.
- Using the calibration partition.
- Suppressing unfavourable results.
- Re-running the evaluation for a different outcome. A post-unlock change creates a new, labelled experiment, and this result stays reported.
