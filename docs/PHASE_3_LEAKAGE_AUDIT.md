# Phase 3 leakage audit

**Date:** 2026-12-16 · **Environment:** Python 3.11.9, polars 2.2.0, pyarrow 26.0.1, exchange_calendars 4.13.4, numpy 2.4.6, PyYAML 6.0.5 · **Scope:** Phase 3 code on the deterministic **synthetic** fixture universe (`src/marketpulse/datasets/fixtures.py`). No real dataset exists (Phase 2 is absent), so this audit certifies the **code**, not any dataset.

## Result

**57 of 57 Phase 3 tests pass** (`pytest tests/leakage tests/unit/test_phase3_*.py tests/integration -vv`, 12.89 s). The full repository suite gives **117 passed**. The per-test list is reproduced in §4.

**Mutation check (is the suite capable of failing?).** Two deliberate leaks were injected by monkeypatching the pipeline, then the end-to-end comparison was re-run:

| Injected leak | Detected by |
|---|---|
| News `available_at` moved 2 days earlier | `news_verified_publication_time_proxy` features differ: **detected** |
| `range_log_mean_5` replaced by the next session's range | `market` features differ: **detected** |

## 1. Controls and their tests

| Spec requirement (§14) | Control in code | Test(s) |
|---|---|---|
| Cutoff uses `America/New_York` across DST | `core.calendar.cutoff_utc`, `session_table` (IANA zone) | `test_cutoff_dst` (2022-11-04/07, 2023-03-10/13) and `tests/unit/test_calendar.py` |
| Next session from the exchange calendar (holidays, early closes) | `session_table.next_session` | `test_target_is_next_calendar_session_and_strictly_after` (Thanksgiving to early close, Christmas, July 4) |
| Target strictly after origin | `build_samples` | same, plus CLI `quality-check` |
| No future bar in origin features | Windows end at t; returns null across basis breaks | `test_truncation_invariance[×3]`, `test_future_bar_perturbation…`, end-to-end `test_truncated_inputs…[×3]` and `test_poisoned_future_inputs…[×3]` |
| Feature availability ≤ cutoff | Inclusive `join_asof(forward)` on cutoff | `test_cutoff_boundary_inclusive` (at cutoff goes in; +1 µs goes to the next origin), `test_every_counted_article_was_available_by_cutoff` |
| Date-only never before its lag session | `cutoff(next session strictly after source_date)` | `test_date_only_lag_uses_calendar` (Fri → Mon; Sun + holiday Mon → Tue) |
| Range and gap labels match independent calculation | Polars implementation vs **SQLite SQL** written separately | `test_independent_sql_agrees_on_every_bar` (all 1,029 prepared bars from 1,031 raw rows, 0 mismatches), `test_label_formulas_and_transforms` |
| Signed gap preserved | `y_gap_signed_log` | `test_label_formulas_and_transforms` |
| Split consistency across close → open | Split-adjusted input contract; `basis_break_before` voids the gap | `test_split_day_gap_has_no_artificial_jump`, `test_seam_voids_gap_but_not_range` |
| Target excluded from its own threshold | Search limited to sessions ≤ t | `test_threshold_never_includes_target_session` (future values set to 99 → threshold unchanged) |
| Exact window and quantile method | Order statistic k = 227 of 252 | `test_threshold_matches_independent_sql_order_statistic` (40 sampled origins vs SQL `ORDER BY … OFFSET 226`) |
| Insufficient history → null, not a fallback | `n_valid ≥ 252` required | `test_insufficient_history_gives_null_not_shorter_window` |
| Duplicates and conflicts | Identical collapsed; conflicting quarantined | `test_duplicates_identical_collapsed_conflicting_quarantined` |
| Invalid OHLC, missing sessions, no forward fill | Reason codes; no fill | `test_invalid_bars_reason_coded[×3]`, `test_missing_session_not_forward_filled` |
| Ticker changes effective-dated | Security master join | `test_ticker_change_keeps_security_identity` |
| Timestamps preserved separately | New columns only | `test_original_timestamps_preserved` |
| Present-day ingestion never used as first-observed | Availability never reads `ingested_at` | `test_ingested_at_never_used_as_availability` |
| Unverified never in features | Demotion plus class filter | `test_claims_without_evidence_demoted[×2]`, `test_unverified_never_counted` (50 injected) |
| Missing coverage ≠ zero | Four coverage states; counts null unless covered | `test_coverage_states_distinguishable` |
| Deterministic duplicate grouping, records kept | `sha1(normalize_url)` | `test_syndicated_duplicates_share_group_and_are_kept` |
| One partition per target session; UNFROZEN never final | `splits.assign_partition`, `require_final` | `test_split_partially_frozen_and_one_partition_per_session` |
| Deterministic rebuild | Logical content hashes | `test_rebuild_is_deterministic`; CLI `rebuild` gives `identical: true` (`78011c8d…`) |

## 2. Known limitations of this audit

- **Fixture-only.** The real Phase 2 inputs do not exist. The controls are proven on synthetic data designed to trigger each case; real-data behaviour, such as FNSPID's vintage seams, depends on Phase 2 setting `basis_break_before` and `adjustment_verified` correctly.
- **Origin-bar finalization is not verifiable for FNSPID** (no source timestamps). Samples carry `origin_bar_availability = unverified_no_source_timestamp`. The 20:00 ET cutoff remains PROVISIONAL (D-003).
- **Text-model leakage is not tested.** No NLP model is used; sentiment and embeddings are BLOCKED (D-023).
- **Date-only lag correctness** depends on the Phase 1 date-semantics verdict. The code enforces the lag; it cannot validate that a source's dates are not earlier than true publication.

## 3. Reproduce

```powershell
.venv\Scripts\python -m pytest tests/leakage tests/unit/test_phase3_labels.py tests/unit/test_phase3_market_features.py tests/unit/test_phase3_news.py tests/integration -vv
.venv\Scripts\python scripts/phase3/mp3.py build --fixture
.venv\Scripts\python scripts/phase3/mp3.py rebuild --manifest data/processed/fixture_build/lineage.json
```

## 4. Test output (2026-12-16)

```text
leakage/test_phase3_end_to_end_leakage.py::test_truncated_inputs_give_identical_features[origin0..2]   PASSED ×3
leakage/test_phase3_end_to_end_leakage.py::test_poisoned_future_inputs_cannot_change_past_features[origin0..2] PASSED ×3
leakage/test_phase3_end_to_end_leakage.py::test_every_counted_article_was_available_by_cutoff         PASSED
unit/test_phase3_labels.py            19 tests PASSED (sessions, DST, ids, ticker change, availability status,
                                      duplicates, 3 invalid-bar reasons, missing session, seam, split day, formulas,
                                      SQL bar agreement, SQL threshold agreement, target exclusion, insufficient
                                      history, strict exceedance, linear vs order statistic)
unit/test_phase3_market_features.py    8 tests PASSED (formulas, min periods, basis break, invalid origin,
                                      truncation ×3, future perturbation)
unit/test_phase3_news.py              13 tests PASSED (timestamps preserved, boundary, date lag, demotion ×2,
                                      ingested_at, observed max, syndication, future, coverage states, counts,
                                      unverified, future-dated)
integration/test_phase3_pipeline.py   10 tests PASSED (contract, views, variants unmixed, common sample,
                                      labels present, exclusion accounting, split, non-test label stats,
                                      no text, deterministic rebuild)
============================= 57 passed in 12.89s =============================
```

The full per-test list is in `logs/phase1/phase3_test_results.txt` (regenerate with the command above).

## 5. Real-data audit (2026-12-16, Track R build `959966b9…`)

`python -I scripts/phase3/real_leakage_check.py` → `reports/phase3/real_leakage_check.json`

| Setup | Result |
|---|---|
| 12 real universe issues (deterministic every-k-th selection), 3 origins (2014-06-16, 2019-03-14, 2021-11-04) | — |
| Truncated inputs: bars ≤ T plus an unusable next-session stub; date-only news with source date < T | Market and all 3 news feature tables **identical** to the full build for every origin ≤ T |
| Poisoned inputs: bars after T × 9; 200 extra date-only articles dated T | **Identical** |
| Total comparisons | **24 / 24 identical**, at least 9,462 rows each. Features only; no labels compared. |
| Mutation: one-session look-ahead injected into the market features | **Detected** (`all_identical: false`, exit 4) |

**Defect found by the real build and fixed:** news coverage was not class-aware, so FNSPID's date coverage produced false `zero_eligible` rows in the observed-time and publication-time views. Fixed with the `timestamp_classes` column on coverage rows, plus a regression test.
