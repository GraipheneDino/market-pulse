# C0 · Last-observation persistence

- **Definition:** ŷ(t+1|t) = y(t). Range: `intraday_log_range`. Gap: `abs_overnight_gap`. Both are the Phase 3 market features at the origin session.
- **Availability:** The origin bar must have been final by the cutoff. For FNSPID this is **unverifiable** (`origin_bar_availability = unverified_no_source_timestamp`).
- **Missing:** If y(t) is invalid (invalid bar; gap at a seam or after a missing session), the forecast is null with reason `origin_value_missing`. **No forward fill** from earlier sessions (spec §5.1).
- **Fitting:** None.
- **Role:** The essential reference. Relative MAE of every other model is computed against C0 on common rows.
- **Limitations:** Coverage is lower than for windowed models wherever y(t) is invalid. For gaps, single-day values are noisy, so persistence is expected to be weak. That is a hypothesis, not a result.
- **Tests:** `test_c0_persistence_no_forward_fill`, `test_c0_and_c4_predictions_truncation_invariant`.
