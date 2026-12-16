# MarketPulse Metric Contract

Metric values are not interpretable without target, sample, time period, split, and comparator context.

## Volatility regression

Report:
- MAE and RMSE in target units
- QLIKE only where the target and estimator satisfy its intended use
- optional rank correlation for cross-sectional ranking
- fold-by-fold and regime-level results

## Unusual-movement classification

Report:
- PR-AUC as a key metric under class imbalance
- ROC-AUC as a secondary ranking metric
- Brier score and log loss
- calibration curve and ECE, including binning method and counts
- precision, recall, and alert rate at predeclared thresholds

## Required metadata

For every metric row include:
- target definition/version
- ticker universe and filters
- evaluation start/end
- observation count and positive prevalence (classification)
- split protocol and fold
- comparator
- aggregation method
- uncertainty interval or a reason it is not reported

## Interpretation cautions

- PR-AUC depends on prevalence.
- Accuracy can be misleading for rare events.
- ECE depends on binning and sample size; never use it alone.
- A lower error metric does not establish economic value.
- Repeated tuning against the final test set invalidates it as a final holdout.
