# 05 · Research implementation plan

**Status:** PROPOSED (2026-12-16). This plan contains **no results**. Every number below is a design parameter, not an outcome.

## 1. Estimands

For issue *i* at origin *t* (formulas in [audit §10](01_PRD_AUDIT.md)):

| Task | Target | Forecast output | Bayes-consistent scoring |
|---|---|---|---|
| T1 Range magnitude | `R_{i,t+1} = ln(H/L)` | Conditional quantiles q50, q90 | Pinball loss at τ (MAE ≡ 2 × pinball at τ = 0.5) |
| T2 Gap magnitude | `G_{i,t+1} = |ln(O/C_prev)|` | q50, q90 | Pinball |
| T3 Range event | `Y^R_{i,t+1}` | P(Y = 1) | Brier, log loss |
| T4 Gap event | `Y^G_{i,t+1}` | P(Y = 1) | Brier, log loss |

**Why quantiles rather than means.** The PRD asks for P50 and P90 (§8.5). A P50 forecast is consistently scored by absolute error, so MAE on P50 is the primary point metric. RMSE is reported as secondary. It is optimal for the conditional mean, not the median, so it can rank models differently.

## 2. Sample definition

An observation `(i, t)` is **eligible** for a task when all of these hold:

- The issue is in the frozen research universe at *t* (point-in-time membership).
- At least 252 valid sessions are available up to *t* (D-009). Required for T3 and T4; applied to T1 and T2 too, so all four tasks share one sample.
- All market features are computable.
- The target session *t+1* is bound, and its target is non-null.

All configurations (A, B, C) and all models within a task use **the identical eligible row set per fold**, asserted by an index hash.

Report the eligible count, exclusions by reason, and event prevalence, per partition and per year.

## 3. Chronological partitioning (PRD §10.1 **REQ**)

```text
|<--------- train --------->|e|<-- validation -->|e|<-- calibration -->|e|<---- test (locked) ---->|
```

- `e` = an embargo of 1 session. Targets are one-step ahead, so 1 session is enough to stop a label from overlapping the next partition's first origin. Keep it explicit anyway.
- All issues on a date fall in the same partition (PRD **REQ**).
- **Dates are UNRESOLVED (D-015).** Procedure:
  1. The FNSPID audit counts Class A and B coverage by year, using no targets.
  2. The owner fixes the test window. PROPOSED: the final ~24 months of usable coverage, to keep a stress regime (2022) inside the test.
  3. Hash the split file.
  4. Only then compute target statistics outside the test window.
- **Walk-forward (supplementary):** expanding window with annual refits. Each fold has its own train, validation and calibration slices in the same proportions. The test window is never used for walk-forward selection.
- **Track P (prospective CAT/KO, 2027):** an independent forward test of the frozen Track R models' contract under Mode B data. It is not pooled with Track R results.

## 4. Baselines (PRD §8.2 **REQ**)

All baselines are computed per issue from information ≤ *t*. For T1, *X* = R. For T2, *X* = G.

| ID | Baseline | Definition | Quantile version |
|---|---|---|---|
| B1 | Persistence | `X̂ = X_t` | Not applicable (point only) |
| B2 | Rolling mean | Mean of `X_{t−19..t}` | — |
| B3 | Rolling median | Median of `X_{t−19..t}` (window PROVISIONAL, 20) | Empirical q90 of the trailing 252 (the "climatological" quantile) |
| B4 | EWMA | `X̂ = λ·X̂_prev + (1−λ)·X_t`. λ chosen on validation from {0.90, 0.94, 0.97}. | — |
| B5 | HAR-style | `ln X_{t+1} = β0 + β1·ln X_t + β2·ln mean5 + β3·ln mean22 + ε`, pooled across issues, fitted on train | Linear quantile regression on the same regressors |
| B6 | Event: climatology | `p = 0.10`, the nominal threshold rate | — |
| B7 | Event: logistic | Logistic regression on B5 regressors plus `X_t / Q_t` | — |
| B8 | GARCH reference (optional, T1 only) | GJR-GARCH(1,1) on close-to-close returns gives σ̂. Map `E[R] ≈ sqrt(8/π)·σ̂`, the expected range of a driftless Brownian motion, then recalibrate linearly on train. | — |

**Handling B5 for the gap target.** `G` can be exactly 0, so `ln G` is undefined. Use `ln(G + c)` with *c* fixed from train (PROPOSED: the train 1st percentile of positive *G*), and report the zero share. Alternatively use a level-space HAR. The choice is made on validation and recorded.

**Rule (PRD §8.2 REQ).** ML must be compared with the **strongest** baseline on validation, not only with B1.

## 5. Machine-learning candidates

| Model | Use | Tuning |
|---|---|---|
| Ridge, Lasso, Elastic-Net, linear quantile regression | T1, T2 | Regularisation strength on validation |
| Regularised logistic | T3, T4 | Same |
| Random Forest | All tasks | Small grid |
| LightGBM | All tasks (quantile objective for T1 and T2) | Pre-declared budget: N trials, random search, a fixed seed list |
| XGBoost | All tasks | Same budget as LightGBM |

**Pooling (D-018, PROPOSED).** One pooled panel model per task. Features are issue-relative: ratios to the issue's own trailing medians plus levels. Per-issue models only as an exploratory comparison.

**Deep learning** is out of scope unless a pre-registered need is demonstrated (PRD §8.3).

## 6. Multimodal design

| Configuration | Features |
|---|---|
| A: Market-only | Price, rolling, volume and market-context features (PRD §7.1) |
| B: News-only | News features plus `issue_id`-agnostic calendar features (day-of-week, elapsed hours to next open). No price history. |
| C: Market + News | A ∪ news |

News feature ladder, added cumulatively and each step evaluated on validation:

- **N1 Activity:** dedup-adjusted article count, publisher count, count / trailing-60 mean, hours since the last article.
- **N2 Sentiment:** FinBERT headline probabilities, aggregated per duplicate group first, then averaged. Dispersion. Article-count-weighted mean.
- **N3 Embeddings:** only if N2 shows validation value. Pre-declared dimensionality reduction fitted on train.

Zero-news encoding: `news_count = 0`, sentiment features set to neutral constants **plus** an explicit `has_news` indicator. The choice of constant is recorded.

News windows are relative to the cutoff:

- **Primary:** `(cutoff(t−1), cutoff(t)]`.
- **Secondary:** trailing 5 sessions.

## 7. Hypothesis tests (pre-registered, D-016)

**Primary family**: 4 comparisons, configuration C vs A, best-on-validation model per configuration, frozen before the test unlock.

| ID | Hypothesis | Task | Primary metric |
|---|---|---|---|
| P1 | H1 | T1 | Pinball loss at τ = 0.5 (≡ MAE/2) on q50 |
| P2 | H2 | T2 | Pinball loss at τ = 0.5 on q50 |
| P3 | H1 (event) | T3 | Brier score |
| P4 | H2 (event) | T4 | Brier score |

**Procedure for each comparison:**

1. Compute the per-date loss differential `d_t = mean_i [L_A(i,t) − L_C(i,t)]`, averaging across issues first because of cross-sectional dependence.
2. Run a Diebold–Mariano-type test on `{d_t}` with a Newey–West HAC variance (lag chosen by a pre-declared rule).
3. Compute a 95% CI for the mean of `d_t` by stationary block bootstrap over dates (block length pre-declared).
4. Apply Holm correction across P1–P4 at family-wise α = 0.05.
5. **Equivalence:** a smallest effect size of interest δ is declared before unlock (D-017, UNRESOLVED; expressed as relative loss reduction). Report TOST equivalence alongside the difference test. Possible outcomes: "improvement", "equivalent within δ", or "inconclusive".
6. Report the relative improvement `mean(d_t) / mean(L_A)` with its CI.

**H3** (target-specific value): the descriptive contrast of P1 vs P2 effect sizes, with a bootstrap CI on the difference. Not part of the primary family.

**Secondary (exploratory, labelled):** B vs A, the news ladder steps, the 95th-percentile event threshold, the 60-session threshold, the Class B analysis, the news-day subsample, per-regime and per-year results, and RMSE, log loss, PR-AUC, precision / recall / F1 at a pre-declared operating threshold.

## 8. Probability calibration (H4, H5)

- **Fitting:** Platt and isotonic, fitted on the calibration slice only. Compare uncalibrated, Platt and isotonic on test.
- **Diagnostics:**
  - Reliability diagram with **equal-mass bins** (10 bins; also report 15 as a sensitivity).
  - Calibration intercept and slope from a logistic regression of y on logit(p).
  - ECE with the binning documented.
  - Brier decomposition (reliability, resolution, uncertainty).
  - Rolling-window (e.g. 63-session) intercept and slope.
  - Per regime.
- **H4 test:** compare calibration slope and intercept across ex-ante regimes (D-027) with a bootstrap CI. Pre-declare the contrast as high-volatility vs other regimes.
- **H5 test:** compare a static calibrator with an **online** recalibration. Platt refits on an expanding window of past outcomes only, or adaptive conformal inference for the q90 coverage. Run sequentially through test using only outcomes from sessions before each origin. Primary metric: Brier (events) and the absolute coverage error of q90.
- **Required caveat:** conformal guarantees assume exchangeability. Under temporal dependence, ACI gives only long-run average coverage bounds. State this in every report.

## 9. Prediction intervals

For the q90 forecasts of T1 and T2:

- Empirical coverage `mean(1[X ≤ q90])` (target 0.90).
- Coverage per regime and per year.
- Pinball loss at τ = 0.9.
- Interval width (q90 − q50).

Higher coverage alone is not better (PRD §10.5 **REQ**). Always report width next to it.

## 10. Distribution-shift analysis (H4 context, PRD §10.6)

| Analysis | Method |
|---|---|
| Feature drift | PSI and Wasserstein per feature, rolling 63 sessions vs the train reference. Top drifted features listed. |
| Target drift | Rolling quantiles of R and G; event prevalence per month |
| Error drift | Rolling pinball and Brier vs B5 / B7 |
| Calibration drift | Rolling intercept and slope (§8) |
| News coverage drift | Articles per issue-day by publisher over time. This separates source drift from market drift. |
| Change detection | CUSUM on the standardised daily loss differential, flagged descriptively |

**Regimes (D-027, PROPOSED):** a benchmark trailing-20-session mean of R, split into terciles with thresholds frozen on train. Named crises (2008, 2020, 2022) are descriptive slices only and never used for selection.

## 11. Leakage test suite (blocking for Phase 3 exit)

1. **Truncation invariance:** features at origin *t* computed on the full data equal the same features computed on data truncated at `cutoff(t)`.
2. **Future perturbation:** randomly perturbing every value with `available_at_utc > cutoff(t)` leaves features at *t* unchanged.
3. **Boundary tests:** an item at exactly the cutoff is included. One microsecond later, it is excluded. Placeholder-midnight records are never Class A.
4. **DST tests:** the cutoff in UTC is correct on both sides of each transition. Under EDT the cutoff is 00:00Z the next day.
5. **Calendar tests:** the target session skips holidays and unscheduled closures. Fixtures: 2001-09-11 to 14, 2004-06-11, 2007-01-02, 2012-10-29 to 30, 2018-12-05, 2025-01-09, plus early closes.
6. **Fit isolation:** scalers, imputers, feature selectors, thresholds and calibrators assert that their fit-row dates fall within the permitted slice.
7. **Label sanity:** shuffling labels within the train fold drives validation skill to the baseline level.

## 12. Governance

- **Pre-registration:** one `experiments/preregistrations/<id>.md` per experiment, committed before running. It states the hypothesis, data snapshot, split hash, models, budget, metrics and test.
- **Test lock:** test rows are physically separated. Access is logged with time, user and experiment. A single unlock per pre-registration.
- **No re-runs until favourable** (PRD §9.3 **REQ**). Any post-unlock change creates a new, labelled experiment, and the original result stays reported.
- **Negative results** are reported with the same template, together with the investigation list in PRD §9.3.

## 13. Claims not permitted without evidence

- "News improves forecasts". Requires P1–P4 with Holm correction.
- "Calibrated". Requires the §8 diagnostics on test.
- "Robust". Requires §10 across regimes.
- Causal language about news, at any time.
- Any number that is not linked to a run manifest.
