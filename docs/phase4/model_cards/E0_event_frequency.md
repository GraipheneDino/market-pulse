# E0 · Historical event frequency (trailing and Beta-smoothed)

- **Availability rule:** The label of the sample with origin *s* concerns session *s*+1 and is known after that session closes. A forecast at origin *t* uses only labels with `target_session ≤ t`.
- **Trailing:** p̂ = n₁/n over the last 252 such labels (`min_prior_labels` = 252). Otherwise null with `insufficient_history`. The window is never shortened.
- **Smoothed (Beta-Binomial):** p̂ = (n₁ + α)/(n + α + β) with α = 1, β = 9 (prior mean 0.10, the nominal 90th-percentile event rate). Defined from the prior alone when n = 0.
- **Fitting:** None. The prior is predeclared and does not use future labels.
- **Labels:** Taken from the Phase 3 event views (252-observation, k = 227 order-statistic policy). They are not recomputed in Phase 4.
- **Tests:**
  - Uses only prior labels.
  - Mutating later labels leaves earlier forecasts unchanged.
  - Smoothing formula checked.
  - Truncation invariance.
- **Limitations:**
  - On the synthetic fixture the trailing estimator is null everywhere, because 252 prior labels never accumulate. This shows the safe-failure path, not a defect.
  - The event rate under the threshold policy is about 10% by construction, so E0 is expected to have little ranking power. Hypothesis only.
