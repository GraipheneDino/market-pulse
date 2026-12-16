---
name: financial-forecasting-research
description: MarketPulse experimental methodology. Pre-registration, statistical baselines (persistence, rolling, EWMA, HAR, logistic, GARCH reference), ML comparison, Market-only vs News-only vs Market+News ablations, scoring rules (pinball, MAE, Brier, log loss, PR-AUC), Diebold-Mariano and block-bootstrap comparisons with Holm correction, equivalence testing of negative results, probability calibration, quantile coverage, distribution-shift and regime analysis, and result reporting. Use when designing, running, evaluating or writing up any forecasting experiment.
---

# Financial forecasting research

## Before you start

- Read `docs/planning/05_RESEARCH_IMPLEMENTATION_PLAN.md` and the decision-log entries D-015 to D-018, D-024, D-027 and D-028.
- Confirm that the point-in-time leakage suite (`tests/pit`) is green for the dataset you will use. If it is not, stop.
- Identify whether the work is **pre-registered** (it can support H1–H5) or **exploratory** (labelled as such everywhere).

## Pre-registration

Write `experiments/preregistrations/<exp_id>.md` **before** running anything that touches validation selection or test. It contains:

- Hypothesis (H1–H5) and comparison IDs (P1–P4).
- Task (T1–T4) and target contract hash.
- Data snapshot manifest(s), split file hash, eligible-sample definition.
- Configurations (A/B/C), model families, hyperparameter budget, seeds.
- Primary metric and test, α, multiple-comparison method, equivalence margin δ (D-017).
- Secondary and exploratory analyses (listed, not open-ended).
- Stopping rule: a single test unlock.

## Baselines first

For every task, implement and report baselines B1–B7 (B8 optional) as defined in the research plan §4, with identical rows and folds. The comparison target for ML is the **strongest baseline on validation**. Beating persistence alone proves nothing (PRD §8.2).

## Scoring (use consistent scoring rules)

| Output | Primary | Secondary |
|---|---|---|
| q50 | Pinball τ = 0.5 (≡ ½ MAE) | MAE, RMSE (RMSE targets the mean, so flag rank changes) |
| q90 | Pinball τ = 0.9, coverage, width | Coverage by regime and year |
| Event probability | Brier | Log loss, PR-AUC, precision / recall / F1 at a pre-declared threshold, calibration diagnostics |

Never use MAPE, and never use accuracy as the primary metric. Always report n, the date range and event prevalence next to each metric.

## Comparing models

1. Compute per-row losses for both models on the **identical** rows (assert the index hash).
2. Average across issues per date to get `d_t = mean_i(L_A − L_C)`.
3. Run a DM-type test on `d_t` with a Newey–West HAC variance (lag rule fixed in the pre-registration). Compute a 95% CI from a stationary block bootstrap over dates.
4. Apply Holm correction across the primary family P1–P4.
5. Run a TOST equivalence test against ±δ. Report one of "improvement", "equivalent within δ" or "inconclusive". **"Not significant" never means "no effect".**
6. Report the relative improvement with its CI, not just a p-value.

Unit-test the comparison code on simulated data with a known effect, both zero and non-zero, before using it on real data.

## Calibration and uncertainty

- Calibrators (Platt, isotonic) fit only on the calibration slice. Online variants use only outcomes final before each origin.
- Report: reliability diagram (equal-mass bins, state the count), calibration intercept and slope, ECE with its binning, Brier decomposition, and rolling 63-session intercept and slope.
- Quantiles: repair crossing by row-wise sorting and log the crossing rate (D-024).
- Conformal or ACI results always carry the caveat that their guarantees assume exchangeability, so under temporal dependence only long-run average coverage holds.

## Distribution shift and regimes

- Regimes come only from the ex-ante variable in D-027, with thresholds frozen on train. Named crisis windows are descriptive.
- Report feature drift (PSI, Wasserstein), target drift, error drift and calibration drift as rolling series. Report news-coverage drift separately, so that a source change is not mistaken for a market change.

## Test-set protocol

- Test rows load only through the unlock script, which writes an access-log entry (time, exp_id, code version).
- One unlock per pre-registration. Any change after the unlock is a new experiment, and the original result stays in the report.
- Never rerun until a favourable result appears (PRD §9.3).

## Reporting (`reports/experiments/<exp_id>.md`)

Required sections:

1. Question.
2. Pre-registration link.
3. Data and sample: snapshot, split hash, n per partition, exclusions, prevalence.
4. Baselines.
5. Models.
6. Primary results with CIs, Holm-adjusted p-values and equivalence verdicts.
7. Calibration and coverage.
8. Regime and shift.
9. Secondary and exploratory analyses (labelled).
10. Negative results and the PRD §9.3 investigation list.
11. Limitations.
12. Reproduction commands.

Every number links to a run id. Write "association", never "causes".

## Validation procedure

1. Re-run the reported experiment from its manifest and confirm that the metrics reproduce (within the stated tolerance for non-deterministic models).
2. Check that row-index hashes match across the compared configurations.
3. Check that the test access log shows exactly one unlock for this experiment.
4. Check that every table in the report states n, dates and units.
5. Cross-check the report against the `science-review` checklist in `.agents/skills/science-review/SKILL.md`.

## Completion criteria

- [ ] The pre-registration existed before the run (Git timestamp earlier than the run timestamp).
- [ ] Baselines are reported under identical rows and folds.
- [ ] Primary comparisons have CIs, multiplicity correction and an equivalence verdict.
- [ ] Calibration and coverage are reported separately from error.
- [ ] Negative and inconclusive results are reported with the same prominence.
- [ ] No invented or unlinked numbers. Results are tagged VERIFIED with run ids.
- [ ] Limitations and deviations from the pre-registration are listed.
