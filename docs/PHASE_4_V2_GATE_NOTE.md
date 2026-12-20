# Phase 4 gate note: statistical baselines on universe v2 (D-014v2)

**Date:** 2026-12-20 · **Command:** `python scripts/phase4/mp4.py run --universe v2` · **Run manifest:** `reports/phase4_v2/run_manifest.json`, content SHA-256 `bce2471f24df6d9ea890a297c7e3159444d843919d58d2721080baa8920adf46`

## 1. Decision: **CONDITIONAL GO** (universe v2)

The Phase 4 protocol of [PHASE_4_GATE_DECISION.md](PHASE_4_GATE_DECISION.md) was rerun unchanged on the universe-v2 Phase 3 build:

- same baseline config (`configs/baselines/baselines_v1.yaml`);
- same split (`configs/splits/split_v1.yaml`);
- static fit on train.

The run is bound to a clean revision. The decision is conditional only because the inputs are conditional (Phase 2 §6 and §8: unverified bar finalisation, assumed news coverage; survivorship reduced but not removed).

## 2. Revision and inputs

| Item | Value |
|---|---|
| Git | `70f9e13` on `finish-research`, **dirty: false** (captured before any output was written) |
| Phase 3 input | `mp-dataset-v2-track-r`, lineage `49d08151…` |
| Precheck | `reports/phase4_v2/precheck.json`: READY. All critical gates pass, including G05 (`reports/phase3_v2/real_leakage_check.json`, 24 / 24 identical). |
| Rows (forecast rows per task, all models) | range 6,951,400 · gap 6,946,220 · range event 2,085,420 · gap event 2,083,740 |

## 3. Validation ranking: Phase 5 references (PHASE_5_SPECIFICATION §4 rule)

The rule is: lowest primary loss on **validation**; test is never consulted. It selects the same models on v2 as on v1.

| Task | Primary reference | Validation loss, v2 (v1) | Co-reference / always reported |
|---|---|---|---|
| RANGE_CONT | **C3 EWMA-5** | MAE 0.00892 (0.00878) | C4 HAR-inspired 0.00897; C0 |
| GAP_CONT | **C2 median-20** | MAE 0.00690 (0.00686) | C0 |
| RANGE_EVENT | **E1 logistic** | Brier 0.0687 (0.0684) | E0 smoothed |
| GAP_EVENT | **E1 logistic** | Brier 0.1220 (0.1231) | E0 smoothed |

## 4. Test metrics (2022–2023), v2 next to v1

These are the Phase 4 baselines' own test results, published under the Phase 4 protocol. They are not used for any Phase 5 choice.

| Task | Model | v2 | v1 |
|---|---|---:|---:|
| Range MAE | C4 HAR-inspired (best on test) | 0.00911 | 0.00913 |
| | C3 EWMA-5 (validation reference) | 0.00963 | 0.00963 |
| | C0 persistence | 0.01174 | 0.01174 |
| Gap MAE | C2 median-60 (best on test) | 0.00601 | 0.00599 |
| | C2 median-20 (validation reference) | 0.00609 | 0.00607 |
| | C0 persistence | 0.00844 | 0.00841 |
| Range-event Brier | E1 logistic | 0.0845 | 0.0852 |
| | E0 smoothed | 0.0963 | 0.0973 |
| Gap-event Brier | E1 logistic | 0.0930 | 0.0934 |
| | E0 smoothed | 0.0953 | 0.0958 |

Source: `reports/phase4_v2/baseline_metrics_*.csv` and `reports/phase4/baseline_metrics_*.csv`.

**Head-to-head on test** (`baseline_head_to_head_*.csv`; common rows; stationary block bootstrap):

- Every continuous baseline is `better` than C0, except **C4 with smearing on gap, which is `worse`** (relative change −7.3%; v2 validation MAE 0.00975 against 0.0081 on v1). The gap ε problem in §10 of the v1 gate doc is larger on v2. The median retransform remains primary.
- E1 is `better` than E0 smoothed for both events: +12.5% (range) and +2.6% (gap).

## 5. What changed from v1

- The universe gains 53 issues and loses 28 per the D-014v2 review, giving 413 issues in total. Eligible rows change by less than 0.2%.
- Losses move by at most 2% relative.
- Rankings on validation are unchanged. On test, the top model per task is unchanged.

The v1 results stay published, and v2 is primary from Phase 5 onward.
