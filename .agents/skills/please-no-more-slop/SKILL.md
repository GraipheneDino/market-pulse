---
name: please-no-more-slop
description: Enforce a strict anti-handwaving quality bar for MarketPulse code, research, experiments, metrics, dashboards, and documentation. Use before accepting deliverables or making performance claims.
---

# Please No More Slop

## Mission

Replace vague confidence with inspectable evidence. A polished artifact is not necessarily a correct artifact.

## Red flags

Reject or challenge:
- "high accuracy", "robust", "real-time", "production-ready", or "state-of-the-art" without operational definitions and evidence
- metrics without date range, sample size, universe, aggregation, and comparator
- backtests with unclear split logic or possible look-ahead
- charts that hide failed periods, missingness, or class prevalence
- claims of news alpha without a market-only comparator and ablation
- probability outputs described as reliable without calibration and reliability analysis
- "data cleaned" without a reproducible quality report
- tests described as passed when they were not run
- provider features inferred from marketing pages rather than docs or an API test
- hardcoded values that should be configuration
- TODOs hidden behind apparently complete interfaces

## Review protocol

For every important claim, ask:
1. What exactly is being claimed?
2. What observation would prove it?
3. What observation would falsify it?
4. What data, period, sample size, and baseline support it?
5. Can another person reproduce it?
6. What important failure case is omitted?
7. Is the wording stronger than the evidence?

## Required metric context

Every reported model metric must identify:
- target definition and horizon
- ticker universe and filtering
- evaluation dates and number of observations
- split / walk-forward design
- benchmark or baseline
- aggregation method and uncertainty interval where appropriate
- class prevalence for classification metrics
- whether threshold selection was isolated from test data

## Challenge questions

### Data
- Are missing rows real market closures or pipeline failures?
- Can every row be traced to its source and timestamp?
- Is historical coverage biased toward surviving securities?

### Modelling
- Does the model beat a naive and a domain-relevant baseline?
- Does the result persist across folds and regimes?
- Is the gain economically or operationally meaningful, not merely statistically detectable?
- Does the news model beat the same model without news?

### Product
- Does the displayed probability mean what the UI says it means?
- Does the system disclose stale data and unavailable predictions?
- Can users inspect why a prediction is missing?

## Verdict

Use one of:
- **Pass:** evidence supports the acceptance criteria.
- **Conditional pass:** useful progress, but named blockers remain.
- **Fail:** correctness, reproducibility, or evidence is inadequate.

Every conditional pass or fail must include the exact remediation needed. Do not invent a universal performance threshold when the correct threshold depends on the dataset; define it before the final test where possible.
