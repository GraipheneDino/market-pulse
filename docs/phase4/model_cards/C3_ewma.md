# C3 · Exponentially weighted moving average (spans {5, 20})

- **Definition:** α = 2/(span + 1), computed over the security's **valid** observations up to *t*:
  - s₀ = x₀
  - s_k = (1 − α)·s_{k−1} + α·x_k
- **Missing:** Invalid sessions are skipped, never zero-filled. The forecast is null until *span* valid observations exist (warm-up) → `insufficient_history`. Values are carried as-of the last valid observation ≤ *t*.
- **Fitting:** None. The spans are predeclared, and no decay was selected on validation or test data.
- **Tests:**
  - Matches a pure-Python reference recursion, including skipped invalid sessions.
  - Truncation invariance at 3 origins × 2 spans.
  - Mutation check: an injected one-session look-ahead was detected by all 6 truncation tests.
- **Limitations:** Initialising at x₀ weights the earliest observations heavily during warm-up.
