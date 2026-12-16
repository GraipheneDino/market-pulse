# MarketPulse Phase 4: Statistical Baselines

**Document type:** Phase implementation specification  
**Version:** 1.0  
**Status:** Prepared; execution is gated by Phase 2 and Phase 3 real-data approval  
**Project:** MarketPulse  
**Scope:** Market-only statistical baselines for next-session intraday-range and overnight-gap forecasting  
**Out of scope:** Financial-news modeling, tree-based ML, deep learning, dashboard development, live deployment

---

## 1. Purpose

Phase 4 establishes defensible statistical reference models for the four MarketPulse forecasting tasks:

1. Continuous next-session intraday range magnitude.
2. Continuous next-session overnight gap magnitude.
3. Probability of an unusual next-session intraday range event.
4. Probability of an unusual next-session overnight gap event.

These baselines are the reference against which Phase 5 market-only ML and Phase 6 news-enhanced models will be compared. Their purpose is not to produce the most sophisticated model. Their purpose is to establish a fair, reproducible, leakage-resistant benchmark.

Phase 4 is **not permitted to claim real-data results until Phase 2 is complete and the Phase 3 real-dataset gate is GO**.

## 2. Current known dependency state

The public repository state inspected on 2026-12-16 records:

- Phase 2 data engineering: not started.
- Phase 3 implementation: code and synthetic tests complete.
- Phase 3 real dataset views: NO-GO / BLOCKED because canonical Phase 2 inputs and a real-data Phase 3 gate are absent.
- No statistical or ML models have been trained and no real performance results exist.

This state must be re-checked against the local repository at execution time. Do not rely solely on the public README or this document.

### 2.1 Mandatory entry gates

Before fitting any baseline on real data, verify all of the following:

- [ ] `docs/PHASE_2_GATE_DECISION.md` exists and is explicitly GO for the applicable historical research data track.
- [ ] Phase 2 canonical bars, security master, canonical news (even though Phase 4 does not use news predictors), and coverage inputs satisfy the accepted Phase 3 input contract.
- [ ] Phase 3 has been rerun on real Phase 2 inputs using the production build path, not `--fixture`.
- [ ] `docs/PHASE_3_GATE_DECISION.md` has been updated and explicitly approves the real `market_only` dataset views required by Phase 4.
- [ ] The market-only continuous and event datasets have non-zero real observations and documented row counts, date ranges, security coverage, label distributions, missingness, and exclusions.
- [ ] The Phase 3 leakage audit passes on the real-data build.
- [ ] D-000 (specification/pilot precedence), D-014 (research universe), D-034 (open-price convention), remaining D-015 split boundaries, and D-017 equivalence margin are resolved and recorded as ACCEPTED where applicable.
- [ ] The training, validation, calibration (if used for probability fitting), and final test boundaries are frozen before model comparison.
- [ ] The final test period remains untouched by model selection.
- [ ] Git is initialized and the source revision is recorded for reproducibility.

If any critical gate fails or is unresolved, stop real-data modeling. Produce `docs/PHASE_4_PRECHECK_REPORT.md` with `BLOCKED` status and exact blockers. It is permissible to write unit tests against deterministic synthetic fixtures, but synthetic results must never be reported as financial forecasting performance.

## 3. Scope and data views

### 3.1 In scope

Phase 4 uses only the approved **market-only** views created by Phase 3. It may use lagged market-derived features and prior target observations that are available at the prediction origin.

Required target/view pairs:

| Task ID | Target | Phase 3 view |
|---|---|---|
| `RANGE_CONT` | `intraday_range_next_session` | `market_only` continuous range |
| `GAP_CONT` | `overnight_gap_next_session` | `market_only` continuous gap |
| `RANGE_EVENT` | `range_event_next_session` | `market_only` range-event |
| `GAP_EVENT` | `gap_event_next_session` | `market_only` gap-event |

### 3.2 Out of scope

- FNSPID or other news features as predictors.
- News sentiment, FinBERT, embeddings, or text models.
- XGBoost, LightGBM, Random Forest, neural networks, or other Phase 5 ML models.
- Multimodal fusion or incremental-news-value claims.
- Automated trading, investment recommendations, or strategy backtests.
- Dashboard and production inference deployment.
- Any use of a provider dataset whose licensing does not permit the intended research use.

News may be used only for source provenance or input-integrity checks; it must not enter a Phase 4 predictor matrix.

## 4. Forecasting contract

For security `i` and forecast-origin session `t`, the forecast is issued at the approved cutoff and predicts the next eligible regular session `t+1`.

The targets follow the accepted Phase 0 / Phase 3 contract. At the time of this specification, the repository README describes:

\[
R_{i,t+1}=\ln(H_{i,t+1}/L_{i,t+1})
\]

\[
G_{i,t+1}=\left|\ln(O_{i,t+1}/C_{i,t})\right|
\]

The accepted target implementation and D-034 open-price convention in the repository take precedence over restating or silently changing these definitions. The target-generation code must be imported from the canonical Phase 3 pipeline; Phase 4 must not reimplement labels independently.

The event labels must be taken from the Phase 3 dataset and its accepted threshold policy. Do not recompute or alter the 252-observation / 90th-percentile event definition in Phase 4.

All predictions must be non-negative for the two magnitude targets. Any clipping or inverse-transform correction must be documented and tested.

## 5. Baseline model catalogue

Every continuous baseline is fitted/evaluated separately for range and gap. Every event baseline is fitted/evaluated separately for range-event and gap-event.

### 5.1 Continuous targets

Implement the following in priority order.

#### C0. Last-observation persistence

Predict the next target using the most recent valid observed value for that security:

\[
\hat y_{i,t+1|t}=y_{i,t}
\]

This is the essential minimum reference. Do not forward-fill across invalid sessions without an explicit accepted rule.

#### C1. Trailing mean

Calculate trailing arithmetic means from valid past observations only. Candidate windows are 5, 20, and 60 sessions, subject to the frozen feature configuration and minimum-history rules.

\[
\hat y_{i,t+1|t}^{(w)}=\frac{1}{w}\sum_{j=0}^{w-1} y_{i,t-j}
\]

The actual valid-observation denominator and missing-session policy must be explicit. Do not silently treat missing values as zero.

#### C2. Trailing median

Calculate trailing medians for 20- and 60-session windows. The median is included because range and gap targets may be skewed and sensitive to extreme observations.

#### C3. Exponentially weighted moving average

Implement EWMA forecasts using predeclared decay configurations (for example spans of 5 and 20 sessions). Define the exact `alpha` convention, initialization, missing-value handling, and warm-up rules in versioned YAML. Select no decay parameter using the final test period.

#### C4. HAR-inspired multi-horizon linear baseline

Implement an interpretable distributed-lag regression separately for range and gap. Because MarketPulse's current targets are high-low range and absolute overnight gap, this must be called a **HAR-inspired range/gap regression**, not HAR-RV and not a realized-volatility model.

Candidate predictors:

- Latest observed target (`daily` component).
- Mean of the most recent 5 valid target observations (`weekly` component).
- Mean of the most recent 22 valid target observations (`monthly` component).

A primary specification may use a log transform to accommodate right-skewed non-negative targets:

\[
z_{i,t}=\log(y_{i,t}+\epsilon)
\]

\[
z_{i,t+1}=\beta_0+\beta_d z_{i,t}+\beta_w\bar z_{i,t}^{(5)}+\beta_m\bar z_{i,t}^{(22)}+u_{i,t+1}
\]

The epsilon, transform, inverse transform, and any retransformation-bias correction must be specified in a versioned configuration and estimated using training data only. Predictions must be finite and non-negative. Report diagnostics for unstable coefficients, singular designs, and insufficient history.

This is an exploratory benchmark, not an assertion that HAR-RV theory transfers unchanged to range and gap targets.

### 5.2 Conditional-volatility model (optional comparator)

GARCH-family models are **not a mandatory primary baseline** for the current range and gap targets. Standard GARCH forecasts conditional return variance, not high-low range or absolute overnight gap directly.

A GARCH comparator may be added only if the implementation defines and validates a mathematically defensible mapping from its return-variance forecast to the exact Phase 3 target. The mapping must be specified before test evaluation, trained only on past data, and evaluated as an ancillary comparator. Do not label a conditional variance forecast as a direct range or gap forecast.

### 5.3 Event-probability targets

Implement these separately for range-event and gap-event.

#### E0. Historical event-frequency baseline

Estimate event probability from prior eligible observations only. Provide a trailing frequency baseline and a smoothed frequency baseline. The smoothing prior and window must be frozen in configuration and must not use future labels.

A suitable Beta-Binomial estimate is:

\[
\hat p_{i,t}=\frac{n_{1,i,t}+\alpha}{n_{i,t}+\alpha+\beta}
\]

where `n1` and `n` are counts from the approved prior window, and `alpha`, `beta` are predeclared prior parameters.

#### E1. Logistic regression (statistical GLM benchmark)

Implement a low-complexity market-only logistic regression using a small, predeclared subset of Phase 3 market features. Use a documented feature list; do not conduct broad feature search. Any scaling, imputation, feature selection, or regularization must be fitted on training data only.

Logistic regression is included as a statistical GLM reference, not as the Phase 5 tree-based ML workstream. Report convergence failures, separation, class imbalance, and coefficient instability.

No news features may be used.

## 6. Evaluation protocol

### 6.1 Split integrity

- Consume the frozen chronological split manifest from Phase 3.
- Do not create random train/test splits.
- Keep all securities observed on the same origin date in the same partition.
- Do not reassign observations to improve scores.
- Do not fit transformations, priors, model parameters, or calibration procedures on validation or test labels unless the frozen protocol explicitly permits the relevant operation.
- Ensure every model forecast for origin `t` uses only information available at `t`.
- A training label may be used only after its target session has occurred and the outcome would have been available at the next forecast origin.
- Do not tune models on the final test set.

### 6.2 Rolling-origin / refit schedule

Implement the approved Phase 0/Phase 3 evaluation schedule. If refit frequency or window type remains unresolved, stop and request an accepted decision rather than inventing one. The schedule must be the same across comparable regression models.

Deterministic trailing-statistic baselines may update each eligible origin using only their past window. Regression models must use a documented expanding or rolling training window and a documented refit cadence.

### 6.3 Primary metrics: continuous targets

Report separately for range and gap:

- MAE (primary point-forecast metric).
- RMSE (secondary, tail-sensitive metric).
- Number of eligible forecasts.
- Security count and date coverage.
- Per-security metrics and macro-average across securities.
- Pooled metrics, clearly labelled as pooled.
- Relative MAE improvement versus C0 persistence, where the denominator is valid.

Optional diagnostic metrics may be reported, but must not replace the predeclared primary metrics after results are observed.

### 6.4 Primary metrics: event probabilities

Report separately for range-event and gap-event:

- Brier score.
- Log loss.
- PR-AUC.
- ROC-AUC only when both classes are present in the evaluation partition.
- Event prevalence and positive/negative counts.
- Per-security and pooled results.
- Reliability table/diagram as a descriptive diagnostic, not a claim of full Phase 7 calibration.

Any threshold-dependent precision, recall, F1, or accuracy must use a decision threshold selected on validation data only and must be reported as secondary. Do not use 0.5 automatically when event prevalence is low.

### 6.5 Model comparison and uncertainty

- Compare models on a common intersection of forecast rows for the primary head-to-head table.
- Also report each model's available-row coverage so common-row evaluation does not hide data attrition.
- Preserve paired forecast errors by security and origin date.
- Use a time-aware/block bootstrap or another justified dependence-aware procedure for confidence intervals when feasible.
- Do not treat security-session rows as independent observations without qualification.
- Do not claim statistical superiority from a small numerical metric difference alone.
- Apply the accepted D-017 equivalence margin where applicable. If D-017 is not accepted, do not invent a margin.

## 7. Reproducibility and artifacts

Every run must record:

- Git commit/source revision.
- Phase 3 dataset version and manifest hash.
- Target and feature configuration hashes.
- Split manifest hash.
- Model specification and hyperparameters.
- Training and prediction date ranges.
- Random seed for stochastic procedures.
- Dependency versions.
- Command and run timestamp.
- Output hashes.

Suggested output structure (adapt to existing repository conventions rather than duplicating directories):

```text
reports/phase4/
  precheck_report.md
  run_manifest.json
  baseline_metrics_continuous.csv
  baseline_metrics_events.csv
  per_security_metrics.csv
  forecast_errors.parquet
  predictions/
  diagnostics/
  model_cards/
  PHASE_4_GATE_DECISION.md
```

Model artifacts and prediction outputs must be stored outside version control when large or data-restricted. Never commit raw provider data, restricted article content, API keys, or credentials.

## 8. Tests

Add tests covering at least:

1. Persistence uses the immediately eligible prior target, not a future or invalid value.
2. Rolling means/medians exclude current/future target labels and obey minimum-history requirements.
3. EWMA initialization and missing-value behavior are deterministic.
4. HAR-inspired features use only target history up to the forecast origin.
5. Log transforms and inverse transforms are finite and non-negative.
6. Regression fitting excludes validation/calibration/test rows.
7. Logistic regression preprocessing is fitted on training rows only.
8. Event-frequency priors use only eligible prior labels.
9. All forecast rows respect target-session chronology.
10. No event label or target value is present in its own predictor matrix.
11. Same-date cross-sectional observations remain in the same split.
12. Model output coverage and exclusion reasons reconcile.
13. Re-running with identical inputs/config/source revision produces identical deterministic outputs where expected.
14. Empty, one-class, singular, insufficient-history, and all-missing edge cases fail safely with reason codes.
15. Test-period data mutations do not alter earlier forecasts or fitted parameters.

Use synthetic fixtures for unit and mutation tests. Use real Phase 3 datasets only after entry gates pass.

## 9. Phase 4 deliverables

Required:

- Baseline model implementations for all four task IDs.
- Versioned baseline configuration.
- CLI entry point integrated with existing project conventions.
- Unit, integration, chronology, and leakage tests.
- Run manifest and reproducible outputs.
- Continuous-target comparison report.
- Event-probability comparison report.
- Per-security diagnostics.
- Model cards describing assumptions and limitations.
- `docs/PHASE_4_GATE_DECISION.md`.

## 10. Acceptance criteria

Phase 4 can receive GO only if:

- All entry gates in §2.1 pass.
- All four task IDs have valid, non-empty real-data evaluation outputs.
- The required C0-C4 continuous baselines run or any infeasible model is explicitly documented with a justified reason and owner-approved disposition.
- E0 and E1 event baselines run for both event targets, or infeasibility is documented and approved.
- All primary metrics are calculated using the frozen partitions.
- No final-test tuning occurred.
- Leakage and chronology tests pass.
- Model outputs are reproducible and lineage is complete.
- Limitations, coverage, and negative findings are disclosed.

A GO decision does **not** require a sophisticated model to outperform persistence. It requires a valid, reproducible statistical reference. A baseline may legitimately perform poorly.

## 11. Prohibited actions

Claude Code must not:

- Start Phase 5 tree-based ML or Phase 6 news integration.
- Use news features in Phase 4 predictors.
- Use synthetic fixture metrics as real MarketPulse results.
- alter target definitions, event thresholds, universe, cutoff, or split boundaries without an accepted decision-log entry.
- use the final test set for feature, hyperparameter, model, window, or threshold selection.
- claim GARCH directly predicts range/gap without a validated mapping.
- suppress failed models or unfavorable results.
- claim a model is superior without the approved comparison procedure.
- proceed when Phase 2/3 inputs, licensing, or split decisions are blocked.

## 12. Final gate decision format

`docs/PHASE_4_GATE_DECISION.md` must contain:

1. Executive decision: GO / CONDITIONAL GO / NO-GO.
2. Repository revision and environment.
3. Phase 2 and Phase 3 gate evidence.
4. Dataset versions, hashes, row counts, dates, securities, and target distributions.
5. Models implemented and models omitted with reasons.
6. Evaluation protocol and split boundaries.
7. Metrics for range, gap, range-event, and gap-event.
8. Coverage and exclusion reconciliation.
9. Leakage/chronology/reproducibility test results.
10. Known limitations and unresolved decisions.
11. Exact prerequisites for Phase 5.

If any entry gate is blocked, issue NO-GO for real-data modeling, state the blockers, and stop. Do not fabricate an execution result.
