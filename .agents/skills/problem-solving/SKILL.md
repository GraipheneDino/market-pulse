---
name: problem-solving
description: Diagnose MarketPulse bugs, data anomalies, model failures, performance issues, and architecture problems using reproducible root-cause analysis. Use when something is broken, inconsistent, unexpectedly weak, or technically ambiguous.
---

# Problem Solving

## Mission

Find the smallest verified root cause and implement or recommend a proportionate fix without masking symptoms.

## Workflow

1. **Restate the failure.** Include expected behavior, observed behavior, scope, and impact.
2. **Establish evidence.** Inspect code, logs, configs, data samples, recent changes, and environment. Do not guess from an error headline.
3. **Reproduce.** Create the smallest deterministic reproduction. Record versions, seed, date range, and command.
4. **Generate hypotheses.** List plausible causes and a discriminating test for each.
5. **Test one cause at a time.** Prefer instrumentation and minimal experiments over broad rewrites.
6. **Identify root cause.** Explain the mechanism and evidence that rules out alternatives.
7. **Fix narrowly.** Avoid unrelated refactors. Preserve interfaces unless change is necessary.
8. **Regression test.** Test the original failure and adjacent behavior.
9. **Audit downstream impact.** Check data contracts, labels, feature timestamps, evaluation, and documentation if affected.
10. **Record the resolution.** Include root cause, fix, test output, limitations, and rollback path.

## MarketPulse diagnostic checklist

### Data pipeline
- duplicate keys and duplicate vendor records
- missing sessions, unexpected gaps, stale observations
- timezone conversion and daylight-saving boundaries
- symbol changes, delistings, ticker reuse, corporate actions
- adjusted versus unadjusted price inconsistencies
- pagination truncation, rate-limit retries, partial writes
- news duplicates, corrections, late arrivals, wrong ticker mapping

### Targets and features
- target window aligned to exchange calendar
- label computed from the intended price series
- features available by the prediction cutoff
- no future joins, backward/forward fill mistakes, or target leakage
- event threshold fitted only on permitted training history

### Modelling and evaluation
- split boundaries and embargo/gap logic
- preprocessing fitted only on training folds
- class imbalance and prevalence drift
- baseline correctness
- metric implementation and aggregation level
- calibration fitted on held-out calibration data
- seed sensitivity and fold variance

## Required report

```markdown
Failure:
Expected:
Observed:
Reproduction:
Evidence:
Hypotheses tested:
Root cause:
Fix:
Regression tests:
Downstream audit:
Residual risk:
```

## Rules

- Do not label correlation as root cause.
- Do not change several variables at once in a diagnostic experiment.
- Do not silently drop problematic rows to make a metric improve.
- If reproduction is impossible, say so and identify the missing evidence.
