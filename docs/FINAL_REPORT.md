# MarketPulse final research report

**Date:** 2026-12-25 · **Branch:** `finish-research` (not pushed) · **Evidence status:** REAL, FNSPID Track R, universe v2, historical research only, non-commercial (CC BY-NC 4.0, D-025)

MarketPulse forecasts next-session **risk**, not direction. It gives no trading advice. Every number below cites a committed output file. The run manifests listed in §9 record the revision, configuration hash and code version behind each number.

## 1. Summary

| Question | Answer on 2022–2023 test data | Evidence |
|---|---|---|
| Does a market-only ML model beat the strongest statistical baselines? | **Mostly yes, modestly.** Gap size +3.0%, range size +3.6%, gap-event Brier +3.8% vs the validation-chosen references. Range-event Brier: inconclusive (−1.8%). **The HAR-inspired baseline C4 still beats ML on range size by 1.9%.** | [PHASE_5_GATE_DECISION.md](PHASE_5_GATE_DECISION.md) |
| Does news add predictive value beyond market data? | **No, for the only news class that could be tested** (FNSPID date-only headline activity, lagged one session). Gap size and both event tasks are equivalent within ±2%. Range size is negligibly worse (−0.26%). Timely news was not testable. | [PHASE_6_GATE_DECISION.md](PHASE_6_GATE_DECISION.md) |
| Is the value range- or gap-specific (H3)? | Descriptively, news hurts range slightly more than gap: difference −0.26%, CI [−0.39, −0.10]. Neither effect is a gain. | Phase 6 §4 |
| Does calibration degrade in high volatility (H4)? | **Not detected** after Holm. Range-event slope and intercept differ with raw p of 0.038 and 0.024; Holm p 0.11 and 0.10. | [PHASE_7_GATE_DECISION.md](PHASE_7_GATE_DECISION.md) |
| Does online updating beat static calibration and intervals (H5)? | **Not detected** (4 of 4 null). ACI is closest to nominal 90% coverage (0.902 range, 0.904 gap), but not significantly better than static conformal. | Phase 7 §4–5 |

The project's answer to its central question is a **well-bounded negative result**. On 2022–2023 data, lagged FNSPID headline counts do not improve next-session range or gap risk forecasts once market history is in the model.

## 2. Question and scope

| Item | Definition |
|---|---|
| Range target | `ln(H/L)` of the next regular XNYS session |
| Gap target | `|ln(O_next / C_t)|` |
| Event targets | The target exceeds the issue's own trailing-252 90th percentile: strictly above the 227th smallest of the previous 252 valid values. Range and gap are separate throughout. |
| Forecast origin | Session *t*, cutoff 20:00 `America/New_York` (provisional). An input is usable only if `available_at_utc ≤ cutoff_utc(t)`. |
| Corrected formulas | [docs/planning/01_PRD_AUDIT.md §10](planning/01_PRD_AUDIT.md) (PRD §4 is corrupted) |

**Hypotheses** (research plan §7):

- **H1 / H2:** news adds value for range / gap. Tested as P1–P4 in Phase 6.
- **H3:** the value is target-specific.
- **H4:** calibration differs by volatility regime.
- **H5:** online updating beats static calibration.

The ML-vs-baseline comparison is in Phase 5.

**Out of scope:** live forecasting (Mode B is blocked because there is no licensed live provider), direction or returns, sentiment (D-050), and verified-time news (Phase 3 NO-GO).

## 3. Data and universe

| Item | Value | Source |
|---|---|---|
| Prices | FNSPID daily bars, split-adjusted, not dividend-adjusted. Two download vintages are spliced, and the gap target is voided at the seams (D-033). | [FNSPID_PRICE_AUDIT.md](../reports/FNSPID_PRICE_AUDIT.md) |
| News | FNSPID headlines and metadata only, never bodies (D-025). 98.6% of ticker-tagged records are date-only, so news is usable only from the next session's cutoff (`date_only_lagged`). | [NEWS_TIMESTAMP_AUDIT.md](../reports/NEWS_TIMESTAMP_AUDIT.md), [PHASE_3_GATE_DECISION.md](PHASE_3_GATE_DECISION.md) |
| Universe | `mp-universe-liquid200-v2` (D-014v2). The 200 most liquid US operating companies per year, 2010–2023, with an SEC deny-list equity filter: **413 issues**. v1 (388 issues, allow-list) stays published. v2 restores about 61 renamed, acquired or delisted firms that v1 had dropped. | `reports/phase2_v2/phase2_manifest.json` (content `36627fdc…`), `universe_by_year.csv` |
| Dataset | `mp-dataset-v2-track-r`, `data/processed/phase3_v2`, lineage `49d08151…`. Real leakage check: 24 / 24 identical. | `reports/phase3_v2/real_leakage_check.json` |

**Splits** (D-015, by target session; chronological). Row counts are for the range task, from `data/processed/phase5_v2/predictions/RANGE_CONT.parquet`, model M2_F2. 577 further rows are unassigned (they fall between partitions).

| Partition | Sessions | Rows | Issues | Used for |
|---|---|---:|---:|---|
| Train | 2010-01-04 to 2018-12-28 | 451,315 | 326 | fitting |
| Validation | 2019-01-02 to 2020-06-29 (includes COVID) | 74,374 | 244 | selection, freeze comparisons, precision rule |
| Calibration | 2020-07-01 to 2021-12-30 | 68,993 | 235 | calibrators and conformal offsets only |
| **Test** | 2022-01-03 to 2023-12-28 | 99,881 | 242 | opened once, jointly for Phases 5–7 (D-052) |

## 4. Baselines (Phase 4, universe v2)

Source: [PHASE_4_V2_GATE_NOTE.md](PHASE_4_V2_GATE_NOTE.md), run content `bce2471f…`. Primary references were chosen by lowest validation loss; test was never consulted.

| Task | Primary reference | Also reported |
|---|---|---|
| Range size | C3 EWMA-5 | C4 HAR-inspired, C0 persistence |
| Gap size | C2 rolling median-20 | C0 |
| Range / gap event | E1 logistic | E0 smoothed base rate |

Test MAE (Phase 5 test metrics, identical rows):

| Target | Model | MAE |
|---|---|---:|
| Range | C4 | 0.009112 |
| | C3 | 0.009625 |
| | C0 | 0.011737 |
| Gap | C2 | 0.006092 |
| | C0 | 0.008440 |

## 5. Market-only ML vs baselines (Phase 5)

**Selection:**

- Candidates: M1 (ridge for size, L2 logistic for events, NumPy) and M2 (LightGBM, D-049), on feature sets F1 and F2.
- Selection used rolling-origin folds plus a VAL fold, with no test rows (`reports/phase5/selection.json`, clean revision `6cd3f9c`).
- **M2_F2 was selected for all four tasks.**

**Inference** (D-016):

- Per-date loss differential, then DM-HAC with HLN and t(499), a stationary bootstrap (block 20, 1,000 draws) and Holm.
- Equivalence (δ = 2%) was unattainable under D-046 for every Phase 5 task.

**Primary results** (`reports/phase5/test/primary_comparisons.csv`):

| Task | vs | Rel. improvement | 95% CI | Holm p | Verdict |
|---|---|---:|---|---:|---|
| Range size | C3 EWMA-5 | +3.58% | [+1.97, +5.01] | 1.4e-5 | improvement |
| Gap size | C2 median-20 | +2.99% | [+2.14, +3.87] | 2.2e-9 | improvement |
| Range event | E1 logistic | −1.79% | [−4.40, +1.40] | 0.193 | inconclusive |
| Gap event | E1 logistic | +3.81% | [+2.09, +6.03] | 2.4e-4 | improvement |

**Negative and secondary findings** (`secondary_comparisons.csv`):

- ML vs C4 on range size: **−1.86%** [−2.77, −0.93].
- For range events, the simpler M1 logistic models have a lower test Brier than M2 (0.0841 vs 0.0860).

**Upper quantile:** M2 q90 beats the trailing-252 empirical q90 (Q0) in pinball loss:

| Target | Rel. improvement | 95% CI |
|---|---:|---|
| Range | +12.6% | [+7.2, +19.1] |
| Gap | +6.8% | [+4.0, +9.5] |

The original evaluator output compared Q0 with itself because a model-name selector matched both names. That comparison was recomputed, labelled, as a post-unlock correction. The fix changed no model, prediction or primary result (D-057; `reports/phase5/test/corrections/`).

## 6. Does news add value? (Phase 6)

**Design:** A is the frozen Phase 5 model, B is news plus calendar, and C is A plus 13 N1 news-activity features. A's learner, hyperparameters and rounds are reused for B and C, so the comparison is ceteris paribus. The A refit reproduced Phase 5 exactly. Equivalence was attainable for all four tasks (validation half-widths 0.07–0.33%).

**Results** (`reports/phase6/test/primary_P1_P4.csv`):

| ID | Task | C vs A | 95% CI | Holm p | Verdict |
|---|---|---:|---|---:|---|
| P1 | Range size | −0.258% | [−0.387, −0.111] | 3.9e-5 | worse (also inside ±2%) |
| P2 | Gap size | −0.003% | [−0.039, +0.036] | 1.0 | equivalent within ±2% |
| P3 | Range event | −0.086% | [−0.178, +0.016] | 0.19 | equivalent within ±2% |
| P4 | Gap event | −0.029% | [−0.159, +0.083] | 1.0 | equivalent within ±2% |

- **News alone (B) is much worse than market-only:** −73% (range), −16% (gap), −11% and −6.5% (events).
- Restricting to the 61% of test rows with news does not reveal a gain.
- **Validation agreed with test before the unlock:** C vs A was between −0.34% and +0.17%.

**Per timestamp class:**

| Class | Result |
|---|---|
| Date-only lagged | No incremental value |
| Verified-time (Class A) | Not testable (NO-GO) |
| Inferred-time | Not admissible |
| Sentiment | Infeasible (torch blocked by Application Control, D-050) |

## 7. Reliability, intervals and shift (Phase 7)

Calibrators and conformal offsets were fitted on the calibration partition only, then frozen.

| Finding | Value | Source |
|---|---|---|
| Range-event calibration | Static Platt: ECE 0.042 → 0.013, Brier 0.0860 → 0.0837 | `reports/phase7/test/calibration_metrics.csv` |
| Gap-event calibration | Uncalibrated is best (ECE 0.007). Static Platt worsens it (0.021); the validation backcast showed the same. | same |
| H5 (online vs static) | 4 of 4 "no difference detected" (Holm p 0.74–1.0) | `primary_H4_H5.csv` |
| H4 (high vs mid regime) | 4 of 4 "no regime difference detected" (Holm p 0.10–0.98) | same |
| q90 coverage, nominal 0.90 | Range: raw 0.920, static conformal 0.888, **ACI 0.902**, Q0 0.894. Gap: raw 0.890, static 0.878, **ACI 0.904**, Q0 0.894. | `interval_metrics.csv` |
| Year stability | Q0 coverage swings 0.84 (2022) → 0.95 (2023). ACI stays at 0.89–0.92. | `slices_intervals.csv` |
| Shift | Test range level is +41% vs train. No low-volatility test session. Event prevalence: calibration 4.5–5.0%, test 10.6%. The long-window range features show the largest feature drift (mean PSI 1.4–1.6). | `target_drift.csv`, `feature_drift_top.csv` |
| Change detection | CUSUM (k 0.5, h 5) alarms: RANGE_CONT 1 (2022-05-12), RANGE_EVENT 6 (all towards ML improving vs E1), gap tasks 0 | `test_results.json` |

Conformal and ACI guarantees assume exchangeability. With serially dependent daily panels, ACI offers only long-run average coverage bounds.

## 8. Limitations

1. **Survivorship.** The universe is drawn from FNSPID's ticker set, and delisted and acquired firms remain under-represented even in v2. Results describe large, liquid US operating companies, not the market.
2. **Date-only news.** All news evidence is at least one session old. **The null result says nothing about timely, intraday-timestamped or content-based news.**
3. **FNSPID licence.** CC BY-NC 4.0 (the sources conflict; the stricter reading is applied, D-025). Non-commercial research use only. Article text is not redistributed.
4. **No live data.** Mode B (live forecasts) is blocked: no live source is licensed for this use (Phase 1 gate; e.g. Massive's terms restrict ML training and display, D-035, still UNRESOLVED). The 20:00 ET cutoff and news latency are unvalidated. The dashboard is historical replay only (Phase 8a, D-048).
5. **Bar quality.** Bar finalisation and corporate-action adjustments are not independently verified (Phase 2 §6 and §8). Gap targets are voided at vintage seams.
6. **One test window.** 2022–2023 is a single two-year, high-volatility period with no low-volatility regime. It is now spent. Any further model or protocol change (e.g. C4 as reference, no calibration for gap events, news-specific tuning) is a new `*_v2` experiment and needs data that has not been looked at.
7. **Delegated decisions.** D-000, D-014, D-015, D-017, D-034, D-040, D-041, D-043 and all later entries marked "by delegation" were made by delegation, as the decision log records. They are binding for this study, but the owner has not reviewed them individually.
8. **Known defects, recorded and not patched mid-protocol:**
   - M1 ridge numerical blow-up on GAP_CONT fold Y2017 (D-056; selection unaffected).
   - The Phase 5 q90 reporting defect (D-057; corrected and labelled).
   - Phase 0 supporting documents are missing (D-002).

## 9. Reproducibility

**Environment:**

- Python 3.11.9 in `.venv`, with polars 2.2.0, numpy 2.4.6, pyarrow 26.0.1, LightGBM 4.7.0, scipy 1.17.1, exchange_calendars 4.13.4 and PyYAML 6.0.5.
- DuckDB and torch are blocked by Windows Application Control and are not used.

**Configs and hashes:**

| Config | SHA-256 |
|---|---|
| Split `configs/splits/split_v1.yaml` | `21045f6e…` |
| Baselines `configs/baselines/baselines_v1.yaml` | `7f76a5f5…` |
| Phase 5 `configs/ml/phase5_v1.yaml` | `6c53b460…` |
| Phase 6 `configs/ml/phase6_v1.yaml` | `90b90d51…` |
| Phase 7 `configs/ml/phase7_v1.yaml` | `68eea1ac…` |

| Pre-registration | SHA-256 | Commit |
|---|---|---|
| Phase 5 | `e56b8269…` | `d6fcfaa` |
| Phase 6 | `f48c4dbf…` | `753ab27` |
| Phase 7 | `74ecc4af…` | `e401753` |

**Commits** (`finish-research`):

| Commit | Content |
|---|---|
| `6cd3f9c` → `7a68763` | Phase 5 precheck → selection outputs |
| `cac02b0`, `2327ec7` | Phase 5 fit, freeze |
| `1a3f79c`, `c76558c` | Phase 6 fit, freeze |
| `dbb49a9`, `0d63990` | Phase 7 precheck, freeze |
| `cbca4e9` | Joint test unlock log (one entry per phase; revision `0d63990`, clean; 2026-12-25T10:56:13Z) |
| `e0090d4`, `38ccff0`, `7c9030c` | Phase 5, 6, 7 test evaluations, each on the clean preceding revision |
| `0ce34a6`, `86eca9e` | D-057 selector fix and labelled q90 correction |

**Manifests:**

- `reports/phase{5,6,7}/freeze.json`;
- `reports/phase{5,6,7}/test/evaluate_manifest.json`, which records the revision, code version, unlock entry, freeze hash and output hashes;
- `reports/phase5/test/corrections/q90_correction_manifest.json`.

**Rebuild** (data is gitignored; outputs are deterministic and hash-checked):

```powershell
.venv\Scripts\python -I scripts/phase2/build_canonical.py --config configs/phase2/fnspid_canonical_v2.yaml
.venv\Scripts\python scripts/phase3/mp3.py build --build-config configs/dataset_build/v2.yaml --dataset-version mp-dataset-v2-track-r --out data/processed/phase3_v2
.venv\Scripts\python -I scripts/phase3/real_leakage_check.py --curated data/curated_v2 --report-dir reports/phase3_v2 --build-config configs/dataset_build/v2.yaml
.venv\Scripts\python scripts/phase4/mp4.py precheck --universe v2 ; .venv\Scripts\python scripts/phase4/mp4.py run --universe v2
.venv\Scripts\python scripts/phase5/mp5.py precheck ; .venv\Scripts\python scripts/phase5/mp5.py select
.venv\Scripts\python scripts/research/run_to_freeze.py          # P5 fit/freeze, P6 precheck/fit/freeze, P7 precheck/freeze; commits each stage
.venv\Scripts\python scripts/research/unlock_test.py --check     # the unlock itself is ONE-TIME and already used
```

The unlock has been used. `mp5/mp6/mp7.py evaluate` will run again against the logged entry and should reproduce the committed test outputs, because predictions are verified against the frozen hashes. Re-running them to obtain different results is prohibited (D-052).

**Tests:** `.venv/Scripts/python -m pytest` covers unit, integration (fixture pipelines for Phases 3–7, API, dashboard, monitor) and leakage (`tests/leakage/`). Fixture outputs are stamped SYNTHETIC.

## 10. What would change the conclusions

These are new experiments, not continuations. Each needs a fresh pre-registration and untouched data, such as 2024 onward from a licensed source.

1. **Verified-time news** (intraday timestamps, a licensed feed), so that "news inside the cutoff window" becomes testable.
2. **Content features** (sentiment or event type), once a permitted NLP runtime exists.
3. **C4 as the range reference**, with a bounded M1 predictor (D-056), as `phase5_v2`.
4. **A survivorship-free universe** from a point-in-time listing source, to replace the FNSPID ticker set.
