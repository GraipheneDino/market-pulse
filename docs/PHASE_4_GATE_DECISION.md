# Phase 4 gate decision: Statistical Baselines (real data, Track R)

**Date:** 2026-12-16 (supersedes the code-only NO-GO of the same date) · **Specification:** `claude-prompts/MarketPulse_Phase_4_Statistical_Baselines_Specification_v1.0.md` · **Command:** `python scripts/phase4/mp4.py run` · **Run manifest:** `reports/phase4/run_manifest.json`, content SHA-256 `475cdeed4a8256da5a777b371b2db76766e0d595d1ea6bdad4f7e792caefbc60`

## 1. Executive decision: **CONDITIONAL GO**

All four tasks have valid, non-empty real-data evaluations:

- C0–C4 and E0–E1 ran on the frozen partitions.
- No final-test tuning occurred.
- Leakage and chronology tests pass.
- The run reproduces byte-for-byte.

The decision is conditional because:

- the inputs are CONDITIONAL GO (Phase 2 and 3 conditions, especially survivorship bias);
- the source revision was recorded from a **dirty working tree**: HEAD `3ba3d63`, with the Phase 2/3/4 changes uncommitted.

**Results apply to large, liquid US operating companies that still file with the SEC (2010–2023, FNSPID prices). They do not describe the full historical market.**

## 2. Repository revision and environment

| Item | Value |
|---|---|
| Git | HEAD `3ba3d63c75aff46a750adf8d4d6d0a360ffb3a8c` on `main`, **dirty: true** |
| Source-code hash | `code_version` `b29e6e775c18…`, recorded in the run manifest |
| Environment | Python 3.11.9, polars 2.2.0, numpy 2.4.6, pyarrow 26.0.1, exchange_calendars 4.13.4, PyYAML 6.0.5. No scikit-learn (D-042). |
| Baseline config | `configs/baselines/baselines_v1.yaml`, SHA-256 `7f76a5f5ee55…`. ACCEPTED (D-040, D-041, D-017) before any real fit. |
| Split | `configs/splits/split_v1.yaml`, SHA-256 `21045f6e9e67…`, FINAL (D-015) |
| Precheck | `reports/phase4/precheck.json`: **READY**, all 14 checks PASS |

## 3. Phase 2 and Phase 3 evidence

- **Phase 2:** CONDITIONAL GO (`docs/PHASE_2_GATE_DECISION.md`, manifest `7de1d79f…`).
- **Phase 3:** CONDITIONAL GO for the `market_only` views (`docs/PHASE_3_GATE_DECISION.md`, lineage `959966b9…`).
- **Real-data leakage audit:** 24 / 24 identical, with the mutation check detected.

## 4. Dataset

Phase 3 dataset `mp-dataset-v1-track-r`, 388 issues, origins 2010-01-04 to 2023-12-27.

| Partition (target sessions) | Range rows | Gap rows | Issues |
|---|---:|---:|---:|
| train 2010-01-05 to 2018-12-28 (fitting only) | 451,715 | 451,515 complete for C4 | 314 |
| validation 2019-01-02 to 2020-06-29 | 74,428 | 74,060 | 233 |
| test 2022-01-03 to 2023-12-28 | 99,885 | 99,885 | 236 |

Non-test target distribution: `docs/PHASE_3_GATE_DECISION.md` §6. Event prevalence:

| Partition | Range | Gap |
|---|---:|---:|
| validation | 13.5% | 15.7% |
| test | 10.7% | 10.6% |

Validation includes the 2020 COVID shock.

## 5. Models run and omitted

| Model | Status |
|---|---|
| C0 persistence; C1 mean 5/20/60; C2 median 20/60; C3 EWMA 5/20 | Ran |
| C4 HAR-inspired (not HAR-RV), median retransform + smearing variant | Ran. Pooled OLS on train only: rank 4; condition number 76 (range) and 101 (gap); 0 negative clips. |
| E0 trailing (252 prior labels) and Beta(1, 9) smoothed | Ran |
| E1 L2 logistic, 4 predeclared features | Ran. IRLS converged in 7 iterations (gradient ≈ 1e-11); no separation. Training prevalence 10.5%. |
| GARCH | Omitted (D-043) |

Fit diagnostics: `reports/phase4/diagnostics/fits.json`. All fits used only target sessions ≤ 2018-12-28.

## 6. Evaluation protocol

- Static schedule (D-041): C4 and E1 are fitted once on `train`. Deterministic baselines use their own trailing window.
- Validation and test are evaluation-only. Calibration is not used in Phase 4.
- MAE is primary and RMSE secondary. Pooled, macro and per-security results are in `per_security_metrics.csv`.
- Head-to-head comparisons:
  - use common rows;
  - take per-date mean loss differences against C0 (continuous) or E0-smoothed (events);
  - use a stationary block bootstrap (mean block 20, 1,000 draws, seed 20261216);
  - report a D-017 equivalence verdict (δ = 2%) separately from the difference verdict.
- The event threshold for secondary metrics is selected on validation only.

## 7. Metrics

### Intraday range (`ln(H/L)`), MAE / RMSE (`baseline_metrics_continuous.csv`)

| Model | Validation MAE | Test MAE | Test RMSE | Test vs C0 (relative MAE, 95% CI of the difference) |
|---|---:|---:|---:|---|
| C0 persistence | 0.01014 | 0.01174 | 0.01816 | reference |
| C1 mean 5 / 20 / 60 | 0.00910 / 0.01038 / 0.01196 | 0.00984 / 0.00980 / 0.00996 | 0.0152 / 0.0151 / 0.0153 | −16.2% / −16.5% / −15.2%, all better |
| C2 median 20 / 60 | 0.01015 / 0.01166 | 0.00956 / 0.00966 | 0.0153 / 0.0155 | −18.6% / −17.7%, better |
| C3 EWMA 5 / 20 | **0.00878** / 0.00966 | 0.00963 / 0.00949 | 0.0149 / 0.0146 | −18.0% / −19.2%, better |
| **C4 HAR-inspired** | 0.00886 | **0.00913** | 0.01495 | **−22.3%** [−24.6%, −20.1%], better |
| C4 smearing | 0.00911 | 0.00933 | 0.01451 | −20.5%, better |

In validation, the 20- and 60-session windows are **not** significantly different from persistence (CIs cross zero, very wide over the 2020 shock). Short-memory models (EWMA 5, C4, mean 5) are significantly better.

### Overnight gap (`|ln(O/C_prev)|`)

| Model | Validation MAE | Test MAE | Test RMSE | Test vs C0 |
|---|---:|---:|---:|---|
| C0 persistence | 0.00890 | 0.00841 | 0.01540 | reference |
| C1 mean 5 / 20 / 60 | 0.00730 / 0.00723 / 0.00757 | 0.00683 / 0.00641 / 0.00632 | 0.0121 / 0.0114 / 0.0113 | −18.9% / −23.7% / −24.8%, better |
| **C2 median 20 / 60** | **0.00686** / 0.00718 | 0.00607 / **0.00599** | 0.0115 / 0.0115 | −27.9% / **−28.8%** [−32.7%, −25.1%], better |
| C3 EWMA 5 / 20 | 0.00723 / 0.00709 | 0.00677 / 0.00637 | 0.0120 / 0.0113 | −19.5% / −24.3%, better |
| C4 HAR-inspired | 0.00712 | 0.00642 | 0.01254 | −23.7%, better |
| C4 smearing | 0.00810 | 0.00737 | 0.01165 | −12.4%, better (worse MAE than the median retransform, as expected) |

Every gap baseline beats persistence in both partitions. Medians lead on MAE: gaps are dominated by near-zero values with a heavy tail.

### Range event and gap event (`baseline_metrics_events.csv`)

| Task / partition | Model | Brier | Log loss | PR-AUC | ROC-AUC |
|---|---|---:|---:|---:|---:|
| Range, test (prevalence 0.107) | E0 smoothed | 0.0973 | 0.349 | 0.116 | 0.532 |
| | E0 trailing (94,827 rows) | 0.0974 | 0.350 | 0.108 | 0.525 |
| | **E1 logistic** | **0.0852** | **0.296** | **0.307** | **0.763** |
| Range, validation (0.135) | E0 smoothed / E1 | 0.1187 / **0.0684** | 0.408 / 0.249 | 0.143 / 0.685 | 0.517 / 0.859 |
| Gap, test (0.106) | E0 smoothed | 0.0958 | 0.343 | 0.116 | 0.532 |
| | **E1 logistic** | **0.0934** | **0.330** | **0.163** | **0.636** |
| Gap, validation (0.157) | E0 smoothed / E1 | 0.1329 / **0.1231** | 0.438 / 0.404 | 0.187 / 0.391 | 0.549 / 0.727 |

Head-to-head on Brier vs E0-smoothed:

- **Range, test:** E1 improves Brier by 12.6% [CI of the relative difference −19.9%, −6.8%], *better*.
- **Gap, test:** E1 improves Brier by 2.7% [−4.9%, −0.8%], *better*. Not established as larger than δ = 2%.
- E0 trailing vs smoothed: within δ = 2% (*equivalent*) in both partitions, but slightly *worse* on test.

Secondary (validation-selected threshold), E1 on test:

- Range: precision 0.43, recall 0.18, F1 0.26.
- Gap: precision 0.20, recall 0.22, F1 0.21.

## 8. Coverage and exclusion reconciliation (`coverage_and_exclusions.csv`)

For every task, model and partition, forecasts plus reason-coded non-forecasts equal all eligible rows (tested).

Non-forecasts in validation and test:

- C0 and C4 on gap: 434 / 57 rows (`origin_value_missing` / `insufficient_history`: the origin gap is invalid, e.g. a seam).
- E0 trailing: 3,600–3,616 / 5,058 rows (`insufficient_history`). Labels exist only inside universe membership, so issues new to the universe lack 252 prior labels. The smoothed variant covers them.

All primary comparisons use common rows (99,885 range and 99,828 gap test rows).

## 9. Leakage, chronology and reproducibility

| Evidence | Result |
|---|---|
| Full test suite | **175 passed** |
| Phase 4 synthetic suites: metrics 7, baselines 12, fixture integration 6, chronology 8, truncation 13 | Pass; 3 / 3 injected leaks detected earlier |
| Real-data Phase 3 leakage audit | 24 / 24 identical; mutation detected |
| Fit isolation (real) | C4 and E1 `train_target_session_max` = 2018-12-28; `fit_partitions = [train]` |
| Reproducibility | An independent rerun (`--out logs/phase1/p4_rerun`) gives the identical content SHA-256 `475cdeed…`, **14 / 14 outputs** matching |

## 10. Limitations and unresolved items

- **Survivorship bias** (Phase 2 §6): firms that left before 2026 are excluded. Results likely overstate the stability of the cross-section.
- **The validation period contains the 2020 shock.** Event prevalence is higher, CIs are very wide, and model rankings differ between validation and test. Persistence beats the long windows less often in calm periods. This is a robustness question for Phase 7, not something to tune here.
- **E0's history is limited to universe membership.**
- **Gap C4:** ε = 2.5e-6 (set by exact-zero gaps) gives a very heavy log tail (residual SD 1.65, smearing factor 2.83). Median retransform is primary; ε sensitivity is untested.
- **Pooled models** ignore issue heterogeneity. Origin-bar finalisation by the cutoff is unverifiable.
- **No result here concerns news.** News value is a Phase 6 question.
- **The working tree is dirty.** Commit, then rerun, to bind the results to a clean revision.

## 11. Prerequisites for Phase 5

1. Commit the Phase 2–4 changes and rerun `mp4.py run` on the clean revision. Expected: identical metrics and a `dirty: false` manifest.
2. A Phase 5 specification naming the ML candidates, feature sets, search budget and pre-registration. The comparison target is the **strongest baseline on validation**:
   - range: C3 EWMA-5 / C4;
   - gap: C2 median-20;
   - events: E1.

   Persistence is not the comparison target.
3. Keep the test window locked for model selection.
4. Owner review of the delegated decisions, especially D-014 (universe and survivorship) and D-017 (δ).

**Stop.** Phase 5 was not started.

## 12. Addendum 2026-12-20: clean-revision rerun (prerequisite 1)

`python scripts/phase4/mp4.py run` was rerun on universe v1 on a committed tree. The two runs differ only where expected:

| Item | Published run (2026-12-16) | Clean rerun (2026-12-20) |
|---|---|---|
| Git | `3ba3d63`, dirty: true | `03c51a4` on `finish-research`, **dirty: false** |
| `code_version` | `b29e6e775c18…` | `445b6f46ea05…` (code changed since; Phase 4 logic did not) |
| Phase 3 input | `959966b9…` (v1) | `959966b9…` (v1, same) |
| Output logical hashes | 14 | **14 / 14 identical** |
| Rows per task | 6,959,820 / 6,954,590 / 2,087,946 / 2,086,257 | identical |
| Content SHA-256 | `475cdeed…` | `d7d8486554894658456275f86eb0720103961987c38fcf0c906b605de19f9035` |

The content hash covers `source_revision` and `code_version`, so it changes with the revision even when every output is identical. Every tracked CSV in `reports/phase4/` was rewritten byte-for-byte unchanged; only `run_manifest.json` changed. The metrics in §7 therefore stand, now bound to a clean revision. Condition 2 of §1 (dirty tree) is **resolved**; condition 1 (conditional inputs) remains.

The universe-v2 rerun of Phase 4 is reported separately in [PHASE_4_V2_GATE_NOTE.md](PHASE_4_V2_GATE_NOTE.md).
