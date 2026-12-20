# Phase 3 gate decision: Forecasting Dataset Construction (real data, Track R)

**Date:** 2026-12-16 (supersedes the code-only NO-GO of the same date) · **Specification:** `claude-prompts/MarketPulse_Phase_3_Forecasting_Dataset_Construction_Specification_v1.0.md` · **Build:** `python scripts/phase3/mp3.py build --dataset-version mp-dataset-v1-track-r` · **Lineage:** `data/processed/phase3/lineage.json`, content SHA-256 `959966b9b7035ba36975f9bee8c90196bd0d51a63ad475ea2d80a0abb93683ce`

## 1. Executive decision: **CONDITIONAL GO**

| Dataset view | Decision | Basis |
|---|---|---|
| **Market-only**, range and gap, continuous and event | **CONDITIONAL GO** | Built from Phase 2 CONDITIONAL GO inputs. Leakage audit passes on real data. Deterministic rebuild. Conditions in §12. |
| Verified observed-time news | **NO-GO** | 0 rows. No source supplies historical first-observed times (`news_coverage_missing` for every sample). |
| Publication-time-proxy news | **NO-GO** | 0 rows. FNSPID clock times are unverified (D-039) and no other source is approved. |
| FNSPID date-lagged news | **CONDITIONAL GO** | D-039 lag rule (timezone-robust); crawl completeness assumed (D-044). Must be labelled as a conservatively lagged research family. |

**Permitted for Phase 4:** the four `market_only` views. News views are not used in Phase 4.

## 2. Prerequisite evidence

| Item | Status |
|---|---|
| Phase 1 gate | `reports/DATA_SOURCE_DECISION_LOG.md`: CONDITIONAL GO (Track R) |
| Phase 2 gate | `docs/PHASE_2_GATE_DECISION.md`: CONDITIONAL GO. Manifest content `7de1d79f54d3…` (rebuilt identically twice). |
| Input contract | `Phase3Inputs.checked` passes, including membership (D-045) and class-aware coverage (see §12) |
| Decisions | D-000, D-007, D-014, D-015, D-017, D-034, D-036, D-039, D-040, D-041, D-043, D-044, D-045 ACCEPTED |

## 3. Source snapshots and input hashes

- FNSPID snapshot `hf-bf9189c41527`. File SHA-256 values are in `manifests/fnspid/hf-bf9189c41527.json`.
- SEC EDGAR entity cache: `data/raw/sec/entity_types.json`.
- Logical input hashes (prefix):

  | Input | Hash |
  |---|---|
  | bars | `59702afa06d5` |
  | security master | `b8b1f35a3b12` |
  | news | `ec2bda38a4aa` |
  | coverage | `f2fdb882f803` |
  | membership | `93217a93e817` |

- Code version (source hash): `5e88ce38a807…`

## 4–5. Dataset versions, row counts and coverage

Dataset version `mp-dataset-v1-track-r` · 697,107 samples · 388 issues · origins 2010-01-04 to 2023-12-27.

| View | Rows |
|---|---:|
| `range_continuous/market_only` | 695,982 |
| `gap_continuous/market_only` | 695,459 |
| `range_event/market_only` | 695,982 |
| `gap_event/market_only` | 695,419 |
| `*/news_only` and `*/market_news`, `date_only_lagged` | same as the corresponding market_only view |
| `*/news_only` and `*/market_news`, `verified_observed_time` / `verified_publication_time_proxy` | **0** |

Partitions (range market_only view, by target session; split `FINAL`):

| Partition | Target sessions | Samples | Issues |
|---|---|---:|---:|
| train | 2010-01-05 to 2018-12-28 | 451,715 | 314 |
| validation | 2019-01-02 to 2020-06-29 | 74,428 | 233 |
| calibration | 2020-07-01 to 2021-12-30 | 69,376 | 233 |
| test | 2022-01-03 to 2023-12-28 | 99,885 | 236 |
| embargo (`unassigned_unfrozen`) | 2018-12-31, 2020-06-30, 2021-12-31 (+ last target 2023-12-29) | 578 | — |

## 6. Label distribution and event frequencies (outside the test window only)

From `reports/label_summary_non_test.csv`. Test-window rows are excluded from every statistic (100,000 samples).

| Family | Eligible (non-test) | Mean | Median | P90 |
|---|---:|---:|---:|---:|
| range `y_range_log` | 596,359 | 0.0228 | 0.0186 | 0.0400 |
| gap `y_gap_abs_log` | 595,574 | 0.0085 | 0.0039 | 0.0143 |
| range event rate | 596,359 | **0.1014** | — | — |
| gap event rate | 595,534 | **0.1047** | — | — |

Event rates near 0.10 are consistent with the 227-of-252 order-statistic threshold policy.

## 7. Features and missingness

- **Market:** 62 features. Highest null fractions in `range_continuous/market_only`: `close_return_60` 3.0%, `close_return_20` 1.2%, `close_return_5` 0.37%, origin gap 0.12%, the 252-window gap statistics 0.006%. Nulls come from minimum-history rules and basis breaks; nothing is imputed.
- **News (date-lagged):** 14 features. `activity_ratio_20` is null 18.9% (zero baseline); `hours_since_last_20` is null 18.1% (no article in 20 sessions). Share of samples with at least one eligible article in the 20-session window: train 79%, validation 91%, calibration 82%, test 87%. This is a feature-coverage statistic, not a target statistic.
- **Not built:** sentiment and embeddings (D-023), benchmark and sector context (D-026).

## 8. News timestamp classes (`reports/news_timestamp_classes.csv`)

| Claimed class → effective | Eligibility | Rows |
|---|---|---:|
| `date_only_lagged` → `date_only_lagged` | eligible | 1,283,398 |
| `date_only_lagged` → `unverified` (unmapped security) | not predictive | 27,795 |
| `unverified_research_only` | not predictive | 2,801 + 136 unmapped |

## 9. Exclusions (market_only views, `reports/exclusions.csv`)

| Reason | Range | Gap | Range event | Gap event |
|---|---:|---:|---:|---:|
| eligible | 695,982 | 695,459 | 695,982 | 695,419 |
| `origin_zero_volume` | 314 | 314 | 314 | 314 |
| `target_bar_missing` | 300 | 300 | — | — |
| `origin_adjustment_unverified` / `adjustment_unverified` | 167 / 165 | 167 / 165 | 167 | 167 |
| `gap_basis_break` (D-033 seams) | — | 518 | — | — |
| `zero_volume` (target) | 138 | 138 | — | — |
| `target_null` | — | — | 619 | 1,140 |
| `insufficient_history` | — | — | — | 42 |
| other (null field, OHLC inconsistent, stale repeat, prev-session missing) | 38 | 43 | 25 | 25 |

## 10. Leakage tests

| Evidence | Result |
|---|---|
| Synthetic suites (Phase 3 unit, integration, leakage) | Pass, within the full suite of **175 passed** |
| **Real-data audit** (`scripts/phase3/real_leakage_check.py` → `reports/phase3/real_leakage_check.json`): 12 real issues × 3 origins (2014-06-16, 2019-03-14, 2021-11-04) × {truncated inputs, poisoned future bars and future-dated articles} × {market, 3 news tables} | **24 / 24 identical** (≥ 9,462 rows per comparison) |
| Real-data mutation check: a one-session look-ahead injected into the market features | **Detected** (`all_identical: false`, exit 4) |

## 11. Reproducibility

- A second Phase 3 build into a separate directory gives the identical content SHA-256 `959966b9…`, with **36 / 36 outputs** matching.
- Phase 2 rebuild: identical `7de1d79f…`.

## 12. Limitations and resolved defects

**Defect found and fixed during this phase.**

- Coverage was not class-aware. The first real build reported the verified-time news views as 695,982 `zero_eligible` rows, false zeros, because FNSPID's coverage counted for classes FNSPID cannot supply.
- Coverage rows now carry `timestamp_classes`. A variant is covered only by sources that supply it.
- Regression test: `test_class_not_supplied_by_any_source_is_coverage_missing_not_zero`. The build was then rebuilt.

**Conditions** (carried from Phase 2):

- Survivorship bias from the current-EDGAR equity filter and the FNSPID file list.
- Origin-bar finalisation by the cutoff is unverifiable (`unverified_no_source_timestamp` on every sample).
- The open-price convention is unverified (D-034).
- News crawl completeness is assumed. The source mix changes in mid-2020 (nasdaq.com only).
- The embargo label is named `unassigned_unfrozen` for historical reasons; it means "not assigned to any partition".

## 13. Per-view decisions

See §1.

## 14. Prerequisites for Phase 4 (all met)

- Phase 2 and Phase 3 gates CONDITIONAL GO.
- Real market-only views approved.
- Split `FINAL`.
- D-017, D-040, D-041 and D-043 ACCEPTED.
- `python scripts/phase4/mp4.py precheck` must report READY before `mp4.py run`.

## 15. Addendum 2026-12-20: universe v2 build (D-014v2)

**Decision: CONDITIONAL GO**, with the same per-view decisions as §1: market-only views and `date_only_lagged` news views are approved; verified-time news views are NO-GO. v2 is the primary universe from Phase 5 onward. The v1 build above is unchanged and remains reported.

| Item | Value |
|---|---|
| Command | `python scripts/phase3/mp3.py build --build-config configs/dataset_build/v2.yaml --out data/processed/phase3_v2 --dataset-version mp-dataset-v2-track-r` |
| Build config | `configs/dataset_build/v2.yaml`, SHA-256 `8574c0c0…`. Identical to v1 except `phase2_inputs` → `data/curated_v2/`. |
| Lineage | `data/processed/phase3_v2/lineage.json`, content SHA-256 `49d0815103175edefa45fe91a06c3d94067aa242fea179867127fb0ddc1e5a44` |
| Samples | 696,482 over 413 issues: train 452,127 · validation 74,517 · calibration 69,059 · test 100,000 · embargo 779 |
| Eligible rows, market-only | range 695,140 · gap 694,622 · range event 695,140 · gap event 694,580 |
| `mp3.py quality-check` | 5 / 5 invariants true |
| Real-data leakage audit | `reports/phase3_v2/real_leakage_check.json`: **24 / 24 identical** (12 issues; 3 origins; truncation and poisoning; market and news features) |

**Market-only exclusions, v2** (range / gap):

| Reason | Range | Gap |
|---|---:|---:|
| `origin_zero_volume` | 417 | 417 |
| `target_bar_missing` | 356 | 356 |
| `origin_adjustment_unverified` / `adjustment_unverified` | 177 / 172 | 177 / 172 |
| `gap_basis_break` | — | 513 |
| `zero_volume` (target) | 166 | 166 |
| other (null field, OHLC inconsistent, stale repeat, previous session missing) | 54 | 59 |

For events, `target_null` is 713 (range) and 1,229 (gap); `insufficient_history` is 44 (gap event).

Label statistics outside the test partition are in `data/processed/phase3_v2/reports/label_summary_non_test.csv`. No label statistic was computed on the test partition.
