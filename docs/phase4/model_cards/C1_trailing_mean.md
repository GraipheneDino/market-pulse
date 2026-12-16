# C1 · Trailing mean (w ∈ {5, 20, 60})

- **Definition:** The mean of the last *w* **valid** observations with session ≤ *t*. It reuses the Phase 3 features `range_log_mean_w` / `gap_abs_log_mean_w` rather than re-implementing them. Those features are already covered by the Phase 3 truncation and perturbation leakage tests.
- **Denominator:** Exactly *w* valid observations (min samples = *w*). Invalid sessions are skipped, never counted as zero.
- **Missing:** Fewer than *w* valid observations gives reason `insufficient_history`.
- **Gap specifics:** Gap statistics are carried as-of the last gap-valid observation ≤ *t* (Phase 3 rule), so a seam session does not break the window.
- **Fitting:** None. The windows are predeclared and were not tuned.
- **Limitations:** Equal weights. Slow to react to regime change at w = 60.
