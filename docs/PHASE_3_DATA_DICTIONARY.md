# Phase 3 data dictionary

**Version:** `mp-target-contract-v1` / `mp-market-features-v1` / `mp-news-availability-v1` · **Date:** 2026-12-16 · Code: `src/marketpulse/{datasets,labels,features,news,lineage}`

All timestamps are UTC (`Datetime[us, UTC]`). The market clock is `America/New_York`. Sessions come from the `exchange_calendars` XNYS calendar. "Valid session" means a bar passing D-008 (see the reason codes below). Every rolling window is counted in valid sessions of that security and **ends at the forecast-origin session t**.

## 1. Sample identifiers (all views)

| Column | Type | Definition |
|---|---|---|
| `sample_id` | str | `sha256(security_id \| origin \| target \| target_definition_version)[:20]`. Deterministic. |
| `security_id` | str | Stable identity from the Phase 2 security master. Never the ticker. |
| `ticker` | str | Ticker effective on the origin date (effective-dated master). Null if unmapped. |
| `ticker_mapping_status` | str | `effective_dated` · `ambiguous_mapping` · `no_effective_mapping` |
| `forecast_origin_session` | date | Session t whose regular close has completed |
| `forecast_cutoff_at` | datetime | 20:00 `America/New_York` on t, in UTC (00:00Z next day under EDT, 01:00Z under EST). Inclusive. PROVISIONAL (D-003). |
| `cutoff_local` | str | `"20:00:00 America/New_York"` |
| `target_session` | date | Next XNYS session after t (calendar, not weekday arithmetic) |
| `target_session_open_at`, `target_session_close_at` | datetime | Scheduled regular open and close (early closes honoured) |
| `target_is_early_close` | bool | Target is an early-close session |
| `origin_bar_availability` | str | `source_timestamp_present` · `unverified_no_source_timestamp` (e.g. FNSPID) · `finalized_after_cutoff` |
| `partition` | str | `test` (target sessions 2022-01-03 to 2023-12-28, ACCEPTED) or `unassigned_unfrozen` |
| `target_definition_version`, `dataset_version`, `source_snapshot_id` | str | Lineage |

## 2. Labels (split-adjusted, not dividend-adjusted OHLC)

| Column | Formula | Null when |
|---|---|---|
| `y_range_log` | `ln(H_split / L_split)` of the target session | Target bar missing or invalid (reason in `range_label_reason`) |
| `y_range_pct` | `100·(exp(y_range_log) − 1)`. A transformed realised label, not an expected-value conversion. | as above |
| `y_gap_signed_log` | `ln(O_split(target) / C_split(previous XNYS session))`. Diagnostic only. | Previous session's bar missing or invalid, basis break, target invalid (`gap_label_reason`) |
| `y_gap_abs_log` | `abs(y_gap_signed_log)`. Primary gap target. | as above |
| `y_gap_pct` | `100·(exp(y_gap_abs_log) − 1)` | as above |
| `target_split_event`, `target_dividend_ex` | Corporate-action flags at the target session | — |

## 3. Event labels (policy `p90_order_statistic`)

| Column | Definition |
|---|---|
| `range_thr`, `gap_thr` | The 227th smallest (k = ⌈0.9·252⌉) of the **252 most recent valid observations with session ≤ t**. The target session can never contribute. |
| `*_thr_n_obs` | Valid observations used (252), or fewer when history is insufficient |
| `*_thr_window_start`, `*_thr_window_end` | First and last session in the window |
| `y_range_event`, `y_gap_event` | `y > thr` (strict; equality gives false). Null if the threshold or the target is null. |
| `y_*_event_reason` | `insufficient_history` · `target_null` |
| `threshold_policy`, `threshold_method`, `threshold_k`, `threshold_q`, `threshold_lookback`, `threshold_policy_version` | Persisted per row |

Sensitivity variants (separate files, `labels/events_<policy>.parquet`): `p90_linear_type7`, `p95_order_statistic` (k = 240).

## 4. Market features (`features/market.parquet`, 62 columns, key `security_id` + `session_date` = origin)

| Feature | Definition |
|---|---|
| `n_valid_sessions` | Count of valid sessions ≤ t. Use it to derive the validity of any window. |
| `close_return_k`, k ∈ {1, 5, 20, 60} | `ln(C_t / C_{t−k})`, k valid sessions back. Null across an adjustment-basis break. |
| `intraday_return` | `ln(C_t / O_t)` |
| `signed_overnight_gap`, `abs_overnight_gap` | Origin-session gap (same validity rules as the gap label) |
| `intraday_log_range` | `ln(H_t / L_t)` |
| `range_log_{mean,median,std,max,p90}_{5,20,60,252}` | Rolling statistics of `ln(H/L)` over valid sessions. `p90` uses linear interpolation. Null if fewer than w observations. |
| `gap_abs_log_{mean,median,std,max,p90}_{5,20,60,252}` | Rolling statistics over gap-valid observations ≤ t, carried as-of to t |
| `log_volume` | `ln(volume)`. Valid bars have volume > 0; zero or missing volume makes the bar invalid (never imputed). |
| `volume_change_1` | `log_volume_t − log_volume_{t−1}` |
| `log_volume_{mean,std}_{20,60}` | Rolling statistics including t |
| `volume_ratio_{20,60}` | `volume_t / mean(volume over the previous w valid sessions)` |
| `volume_z_{20,60}` | `(log_volume_t − mean_prev_w) / std_prev_w` |
| `origin_split_event`, `origin_dividend_ex`, `origin_high_eq_low` | Flags at the origin |
| `market_feature_status` (in views) | `observed` · `origin_bar_invalid` · `no_valid_history` |

Omitted by design: benchmark context (D-026 unresolved) and sector context (no point-in-time mapping).

## 5. News features (per variant; prefix `obs` / `pubt` / `dlag`)

The variants are `verified_observed_time` (`news_obs_*`), `verified_publication_time_proxy` (`news_pubt_*`) and `date_only_lagged` (`news_dlag_*`). They are never merged.

Window w ∈ {1, 5, 20} covers articles with `available_at ∈ (cutoff(t−w), cutoff(t)]`.

| Feature | Definition |
|---|---|
| `news_{p}_count_w` | Eligible articles (duplicates kept, counted) |
| `news_{p}_dupgroups_w` | Distinct duplicate groups (`sha1(normalize_url)`, or the normalised title if there is no URL) |
| `news_{p}_publishers_w` | Distinct publishers |
| `news_{p}_coverage_status_w` | `observed` · `zero_eligible` · `coverage_missing` · `ingestion_failure`. Counts are **null** unless observed or zero_eligible. |
| `news_{p}_hours_since_last_20` | `(cutoff(t) − latest available_at in the 20-session window)` in hours. Null if there is none. |
| `news_{p}_activity_ratio_20` | `count_1 / mean(count_1 over the previous 20 origins)`. Null if the baseline is 0. |
| `news_{p}_variant` | Variant name |

**Not built: sentiment and embeddings** (D-023: no approved NLP model).

### Availability (`news/articles_assigned.parquet`, no title or body)

| Column | Definition |
|---|---|
| `timestamp_class` | Class claimed by Phase 2 (unchanged) |
| `effective_class` | Claimed class, or `unverified_research_only` if the evidence is missing |
| `demotion_reason` | `unmapped_security` · `observed_time_missing_evidence` · `publication_time_missing` · `date_semantics_unvalidated` |
| `available_at` | Observed: `max(first_observed_at, provider_published_at)`. Publication proxy: `provider_published_at`. Date-only: `cutoff(next XNYS session strictly after source_date)`. **Never `ingested_at`.** |
| `eligible_origin_session` | First origin with `cutoff_utc ≥ available_at` |
| `eligibility_status` | `eligible` · `not_predictive` · `after_last_origin_in_range` |
| `dup_group_id` | Deterministic duplicate group |

## 6. Reason codes

Bar level (`origin_bar_reason`, `*_label_reason`):

- `off_calendar`
- `conflicting_duplicate` (identical duplicates are collapsed)
- `null_field`
- `nonpositive_price`
- `ohlc_inconsistent` (tolerance 1e-6 relative)
- `zero_volume`
- `stale_repeat`
- `adjustment_unverified`

Gap only:

- `gap_prev_session_missing`
- `gap_prev_bar_invalid`
- `gap_basis_break` (D-033 seams)

Sample level:

- `target_bar_missing` (never forward-filled)
- `insufficient_history`
- View exclusions are prefixed `origin_…` or `news_…`.
