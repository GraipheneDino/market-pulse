# C2 · Trailing median (w ∈ {20, 60})

- **Definition:** The median of the last *w* valid observations with session ≤ *t*. Reuses the Phase 3 `range_log_median_w` / `gap_abs_log_median_w`.
- **Rationale:** Range and gap are right-skewed. With MAE as the primary metric, a median-type forecast is the natural robust reference.
- **Missing:** Fewer than *w* valid observations gives reason `insufficient_history`.
- **Fitting:** None.
- **Limitations:** Ignores the recency structure within the window.
