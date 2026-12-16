---
name: science-review
description: Independently review MarketPulse statistical design, target construction, feature validity, ML evaluation, calibration, uncertainty, robustness, and empirical claims. Use before accepting an experiment or reporting model performance.
---

# Science Review

## Mission

Determine whether an experiment answers its stated question and whether its conclusions are supported by valid statistical evidence.

## Review sequence

### 1. Question and estimand
- Is the prediction task precisely defined?
- Is the unit of analysis ticker-day, ticker-event, or another unit?
- Is the prediction cutoff explicit?
- Is the forecast horizon aligned to the next trading session?
- Are target and feature definitions stable and versioned?

### 2. Data-generating process
- Are sample inclusion and exclusion rules explicit?
- Are delisted and inactive securities considered?
- Are missing observations and corporate actions handled correctly?
- Are data revisions and news corrections point-in-time safe?
- Is the sample representative of the claimed deployment universe?

### 3. Leakage and validation
- Are splits chronological?
- Are overlapping target windows handled with a gap/embargo where needed?
- Are all transformations fit inside training folds?
- Are thresholds, feature selection, hyperparameters, and calibration isolated from test data?
- Is the final test set untouched until model selection is complete?

### 4. Baselines and comparisons
At minimum consider:
- historical/rolling volatility baseline for regression
- simple linear or regularized model
- simple event-rate or persistence baseline for classification
- market-only versus market-plus-news ablation

Use baselines appropriate to the target and information set. A complex model must justify its additional complexity.

### 5. Metrics
For volatility regression, report MAE and RMSE, and consider rank correlation or QLIKE where its assumptions fit the target definition.

For unusual-movement classification, report:
- PR-AUC (especially under class imbalance)
- ROC-AUC as a secondary ranking metric
- Brier score and log loss
- calibration curve and expected calibration error with bin/sample details
- precision, recall, and alert rate at predeclared operating thresholds

Also report fold-by-fold and regime-level results. Do not rely on one aggregate score.

### 6. Calibration and uncertainty
- Distinguish ranking from probability accuracy.
- Fit calibration only on an appropriate held-out or cross-validated calibration set.
- Compare uncalibrated and calibrated scores.
- Report reliability diagrams and Brier decomposition where useful.
- Use bootstrap or repeated temporal folds for uncertainty where appropriate.
- Do not imply individual prediction confidence intervals unless constructed and validated.

### 7. Robustness
Evaluate:
- high- and low-volatility regimes
- time periods and market events
- sectors and liquidity buckets
- data missingness and delayed news
- alternative but defensible event thresholds
- sensitivity to universe and feature choices

Check performance deterioration under plausible distribution shift. Do not claim robustness from a single split.

### 8. News-specific validity
- Use the earliest defensible availability timestamp.
- Prevent articles published after cutoff from entering features.
- Audit ticker/entity mapping quality.
- Handle duplicates, syndicated articles, updates, and corrections.
- Compare market-only and market-plus-news under identical splits.
- Run ablations by news source, sentiment/topic feature family, and timing where sample size permits.

## Assurance report

```markdown
Experiment:
Review date:
Reviewer:
Question / estimand:
Data and sample:
Target validity:
Leakage review:
Split validity:
Baseline adequacy:
Metrics and uncertainty:
Calibration:
Robustness:
News timing / entity mapping:
Reproducibility:
Limitations:
Verdict: pass | conditional pass | fail
Required fixes:
```

## Non-negotiable

Any known future-information leakage invalidates the affected result. Do not patch the narrative around leakage; fix the pipeline and rerun the experiment.

## Reference

- [Metric contract](references/metric-contract.md)
