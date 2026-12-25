# Phase 6 gate decision: does news add predictive value? (real data, universe v2)

**Date:** 2026-12-25 · **Specification:** [PHASE_6_SPECIFICATION.md](PHASE_6_SPECIFICATION.md) v1 (D-053) · **Pre-registration:** `experiments/preregistrations/phase6_v1.md`, SHA-256 `f48c4dbf…` (commit `753ab27`) · **Commands:** `python scripts/phase6/mp6.py precheck | fit | freeze | evaluate`

## 1. Executive decision

| Scope | Decision |
|---|---|
| Date-only, lagged FNSPID news activity | **CONDITIONAL GO**: the question was answered |
| Verified-time news (news within the cutoff window) | **NO-GO**: not testable, unchanged from the Phase 3 gate |

**Answer, scoped to the one testable news class:** adding date-only, lagged FNSPID headline-activity features (N1) to the frozen market-only model **does not improve** any of the four forecasts on 2022–2023. The results by test:

| Test | Task | Result |
|---|---|---|
| P2 | Gap size | Equivalent to market-only within ±2% |
| P3 | Range events | Equivalent to market-only within ±2% |
| P4 | Gap events | Equivalent to market-only within ±2% |
| P1 | Range size | **Slightly worse**: −0.26%. The difference is statistically detectable but practically negligible; it also lies inside ±2%. |

On its own, news plus calendar (model B) is far worse than market-only on every task, by 7% to 73%.

**This is a negative result for date-lagged headline activity. It says nothing about timely (intraday-timestamped) news, sentiment or article content.** Those could not be tested:

- Class A verified timestamps are NO-GO (Phase 3 gate).
- Sentiment (N2) is infeasible because torch is blocked by Application Control (D-050).

## 2. Revisions, inputs and hashes

| Item | Value |
|---|---|
| Phase 3 input | `data/processed/phase3_v2`, lineage `49d08151…`; news features `features/news_date_only_lagged.parquet` |
| Phase 5 input | frozen `reports/phase5/freeze.json`, SHA-256 `ae57ed01…` |
| Config | `configs/ml/phase6_v1.yaml`, SHA-256 `90b90d51…` |
| Precheck | `reports/phase6/precheck.json`: READY |
| Fit | `reports/phase6/fit.json`, clean revision `1a3f79c`. **The A refit is identical to Phase 5 on all four tasks** (max absolute difference 0.0) |
| Freeze | `reports/phase6/freeze.json` (frozen 2026-12-25T10:54:51Z), SHA-256 `31a93d35…` |
| Joint unlock | `reports/phase5/test_access_log.jsonl`, phase 6 entry, 2026-12-25T10:56:13Z, revision `0d63990`, dirty false (commit `cbca4e9`) |
| Test evaluation | `reports/phase6/test/evaluate_manifest.json`, revision `e0090d4` (clean), code `897137aa…`; committed as `38ccff0` |

## 3. Design (ceteris paribus)

| Configuration | Features | Learner |
|---|---|---|
| **A** market-only | The frozen Phase 5 primary (M2_F2) | LightGBM, as frozen in Phase 5 |
| **B** news + calendar | 13 N1 features + target weekday, target month, early-close flag, hours from cutoff to open. No price history and no `security_id` | A's family, hyperparameters and rounds |
| **C** market + news | A's features ∪ N1 | A's family, hyperparameters and rounds |

**N1 activity features** cover windows of 1, 5 and 20 sessions. For each window: article count, distinct duplicate groups and distinct publishers. Also included: hours since the last article, an activity ratio, and has-news indicators for the 1- and 5-session windows.

**Point-in-time rule:** a date-only record is usable from the cutoff of the first session strictly after its date (`date_only_lagged`).

**Scoring and inference:**

- A, B and C are scored on identical rows.
- Losses: pinball τ=0.5 (= MAE/2) for size; Brier for events.
- Inference follows D-016: DM-HAC with HLN and t(499), plus a stationary bootstrap (block 20, 1,000 draws).
- Holm over P1–P4 at α = 0.05.
- TOST at δ = 2% (D-017). **Equivalence was attainable for all four tasks** under D-046: the validation half-widths are 0.33%, 0.07%, 0.21% and 0.21%.

Test window: 2022-01-03 to 2023-12-28, with 99,881 rows on 500 dates. 61.2% of test rows have at least one article in the 1-session window.

## 4. Primary results P1–P4: C (market + news) vs A (market-only), test

Source: `reports/phase6/test/primary_P1_P4.csv`. Relative improvement = (loss A − loss C) / loss A; positive means news helps.

| ID | Task | Loss C | Loss A | Rel. improvement | 95% CI | DM p | Holm p | TOST p (δ = 2%) | Verdict |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| P1 | RANGE_CONT | 0.004652 | 0.004640 | −0.258% | [−0.387, −0.111] | 1.0e-5 | 3.9e-5 | <1e-100 | **worse** (also within ±2%) |
| P2 | GAP_CONT | 0.002955 | 0.002955 | −0.003% | [−0.039, +0.036] | 0.887 | 1.0 | <1e-100 | equivalent within δ |
| P3 | RANGE_EVENT | 0.086080 | 0.086005 | −0.086% | [−0.178, +0.016] | 0.063 | 0.190 | <1e-100 | equivalent within δ |
| P4 | GAP_EVENT | 0.089481 | 0.089455 | −0.029% | [−0.159, +0.083] | 0.642 | 1.0 | <1e-100 | equivalent within δ |

How to read these:

- **No task shows a gain from news.** Every point estimate is ≤ 0, and every 95% CI lies inside ±0.4%, which is far inside δ = 2%.
- **P1** is "worse" because the decline is statistically detectable after Holm. In size it is about one-eighth of the margin: the 90% TOST interval is [−0.0000160, −0.0000080] in absolute pinball, against a margin of ±0.0000928.

**H3, range vs gap (descriptive; `test_results.json`):** the range effect (−0.258%) minus the gap effect (−0.003%) is −0.255%, with 95% CI [−0.390, −0.099]. N1 hurts range slightly more than gap. Because neither effect is a gain, this is not evidence that news is target-specific in a useful direction.

## 5. Secondary results (test; descriptive)

Source: `reports/phase6/test/secondary.csv`.

| Task | B vs A | 95% CI | C vs A, news days only (61,134 rows) | 95% CI | DM p |
|---|---:|---|---:|---|---:|
| RANGE_CONT | −73.3% | [−96.1, −51.5] | −0.218% | [−0.358, −0.056] | 0.0013 |
| GAP_CONT | −15.8% | [−20.8, −11.6] | +0.021% | [−0.017, +0.062] | 0.39 |
| RANGE_EVENT | −11.1% | [−21.8, −3.0] | −0.071% | [−0.183, +0.034] | 0.15 |
| GAP_EVENT | −6.5% | [−9.7, −4.1] | −0.067% | [−0.249, +0.071] | 0.37 |

- **B alone** has the weakest discrimination: ROC-AUC 0.528 for range events and 0.515 for gap events, against 0.767 and 0.708 for A. Lagged headline counts and calendar effects carry little usable signal about next-session risk.
- **Restricting to rows that have news** does not reveal a hidden gain.

**Slices** (`reports/phase6/test/slices.csv`, C vs A). All are within ±0.51%:

| Task | High regime | Mid regime | 2022 | 2023 |
|---|---:|---:|---:|---:|
| RANGE_CONT | −0.24% | −0.44% | −0.08% | −0.51% |
| GAP_CONT | +0.01% | −0.17% | +0.03% | −0.06% |
| RANGE_EVENT | −0.09% | −0.02% | −0.04% | −0.20% |
| GAP_EVENT | −0.05% | +0.31% | −0.09% | +0.14% |

**Validation (freeze, before the unlock):**

- C vs A was −0.34%, +0.04%, +0.05% and +0.17% (range, gap, range event, gap event).
- B vs A was −54%, −17%, −65% and −25%.

Test agrees with validation in sign and size.

## 6. Per-timestamp-class report (D-013, D-039)

| News class | Status | Result |
|---|---|---|
| Date-only, lagged to the next session's cutoff (`date_only_lagged`) | Tested | No incremental value (above) |
| Verified-time, in the cutoff window (Class A) | **NO-GO**: no verified timestamps in FNSPID (Phase 3 gate) | Not testable |
| Inferred-time (Class B) | Not used. Inferred times are not admissible as point-in-time evidence. | Not testable |
| Sentiment / content (N2) | Infeasible: torch blocked by Application Control (D-050) | Not tested |

## 7. Conditions and limitations

1. **Lag.** The news used here is at least one session old by the time it can be used. Fast-moving information is excluded by design, so this null result is expected to be weaker than one for timely news.
2. **Coverage drift.** FNSPID news coverage changes strongly over time: the share of rows with news rises from 21% in 2010 to 65% in 2023, with a dip in 2021 (`reports/phase7/test/news_coverage_drift.csv`). It is assumed complete within the source, but that is unverified (Phase 2 §8).
3. **Same inputs as Phase 5:** survivorship, unverified bar finalisation and the non-commercial FNSPID licence. Article bodies are never used or shown (D-025).
4. **One learner.** C reuses A's hyperparameters and rounds so that only the features differ. A news-specific tuning would be a new experiment (`phase6_v2`) and needs fresh test data.

## 8. Decision

**CONDITIONAL GO** for the date-lagged question. The answer is **no**: date-only lagged FNSPID headline activity adds no predictive value beyond market data. The differences are bounded within ±2% for gap size and both events, and range size is negligibly worse. **NO-GO** for verified-time news, which remains untested.
