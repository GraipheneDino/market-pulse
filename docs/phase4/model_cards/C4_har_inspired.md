# C4 · HAR-inspired range/gap regression (not HAR-RV)

- **Not a realised-volatility model.** It is an interpretable distributed-lag regression on the range or gap target. HAR-RV theory is not assumed to transfer to these targets (spec §5.1 C4).
- **Model:** z = ln(y + ε)

  z(t+1) = β₀ + β_d·z(t) + β_w·mean(z, last 5 valid) + β_m·mean(z, last 22 valid) + u

- **ε:** 0.5 × the minimum positive y in **training** rows, estimated per task.
  - Caveat: on the synthetic fixture, the gap ε was 3.9e-6 because near-zero gaps exist. That gives ln(G + ε) a heavy left tail.
  - The sensitivity of real-data results to ε must be reported once real data exists.
- **Estimator:** Pooled OLS (NumPy `lstsq`) on training rows whose regressors and label are all present.
  - The fit asserts every training row comes from an allowed partition. Otherwise it raises `partition_violation`.
  - Rank and condition number are recorded. Rank < 4 or condition number > 1e10 raises `singular_design`.
- **Retransform:**
  - Primary: `exp(ẑ) − ε`, which estimates the conditional median under symmetric log errors (MAE is primary).
  - Declared variant: Duan smearing, with the factor estimated on training residuals.
  - Negative values are clipped to 0 and the clip count is logged.
- **Availability:** z(t) only when the origin session is valid (no carry-forward). Window means use valid observations ≤ *t*.
- **Schedule:** PROPOSED static (fit once on `train`). D-041 is UNRESOLVED, so real runs are refused.
- **Tests:**
  - Fit unchanged when every non-train label is mutated.
  - Singular, insufficient-history and empty-training cases fail safely.
  - Predictions finite and non-negative.
  - Truncation invariance.
  - Mutation check: a one-session look-ahead in the regressors was detected.
- **Limitations:** A pooled model across securities ignores heterogeneity. Linear in logs. Cross-sectional dependence is not modelled.
