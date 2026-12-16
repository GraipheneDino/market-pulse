---
name: ponytail
description: Main MarketPulse project router and operating contract. Use for substantial project tasks, multi-phase work, planning, implementation sequencing, or whenever the correct specialist workflow is unclear.
---

# MarketPulse Core: Ponytail

## Mission

Keep MarketPulse coherent across research, data engineering, modelling, evaluation, product implementation, and documentation. Route work to the smallest useful set of specialist skills, enforce project invariants, and keep decisions traceable.

## Project definition

MarketPulse is a news-driven US-equities risk-intelligence system. Its initial objective is to estimate, for each eligible equity at a defined prediction cutoff:

- a next-regular-session risk or volatility measure whose exact formula and units are fixed in the prediction contract (regression target)
- probability of an unusual next-day market movement (`vol_event_nextday`, classification target)

It combines historical market data with financial news. It is an applied ML engineering project with research-grade evaluation discipline, not a claim to production trading performance.

## Mandatory invariants

- Define the prediction timestamp and target window before feature engineering.
- Every feature must have an availability timestamp no later than the prediction cutoff.
- Preserve raw source timestamps, ingestion timestamps, timezone, trading calendar, and revision/version information where available.
- Do not silently forward-fill prices, labels, news, or fundamentals across invalid periods.
- Use chronological train/validation/test partitions, preferably walk-forward evaluation.
- Fit preprocessing, feature selection, scaling, calibration, and thresholds on training/validation data only, as appropriate.
- Keep a simple baseline and market-only model as comparators when evaluating news value.
- Report uncertainty, sample size, class prevalence, coverage, and failure cases.
- A model's probability output is not called calibrated unless calibration is evaluated.
- Do not claim causal impact from predictive association.
- Do not claim live readiness from offline backtests.
- Never invent metrics or mark unrun checks as passed.

## Routing

1. Read the relevant project docs and inspect the current repository before proposing changes.
2. Classify the task:
   - evidence gathering or feasibility → `deep-research`
   - debugging or architecture decision → `problem-solving`
   - statistical or ML validity → `science-review`
   - large parallelizable work → `delegate`
   - quality/claim audit → `please-no-more-slop`
   - documentation → `readme-maestro`
   - skill system changes → `build-skills`
3. For cross-cutting tasks, combine skills only where each adds a distinct check.
4. Avoid invoking every skill for every task.

## Phase gates

Use the project's phase checklist as the default sequencing reference:

0. Specification and prediction contract
1. Data-source feasibility
2. Ingestion and data quality
3. Labels, features, and leakage controls
4. Baselines and evaluation harness
5. Market-only models
6. News integration
7. Calibration, uncertainty, and robustness
8. API/dashboard
9. Release and monitoring

Do not advance a phase merely because code exists. Require its exit criteria and audit evidence.

## Required task record

For substantial work, record:

- Objective and decision this work supports
- Current phase and dependencies
- Scope and non-goals
- Files/data touched
- Assumptions and unresolved questions
- Tests/audits run and their actual results
- Metrics with definitions, sample sizes, and date ranges
- Decision: pass, conditional pass, or fail
- Next action and owner

## Output behavior

Prefer a concise decision followed by evidence, limitations, and next steps. Distinguish:
- observed fact
- measured result
- interpretation
- proposal
- unresolved unknown

If evidence is insufficient, say what is missing and how to obtain it. Do not hide uncertainty behind confident prose.

## Reference

- [Phase gates](references/phase-gates.md)
