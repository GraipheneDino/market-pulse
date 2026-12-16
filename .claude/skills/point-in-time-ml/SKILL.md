---
name: point-in-time-ml
description: Leakage-safe construction of MarketPulse features, targets (intraday range, overnight gap), rolling event thresholds, as-of joins of news to forecast origins, chronological splits with embargo, and fold-isolated fitting of scalers, imputers and calibrators. Use whenever code computes a feature, label, threshold, split, or anything fitted to data, and before any model is trained.
---

# Point-in-time ML

## The one rule

For origin session *t*, with cutoff `cutoff_utc(t)` (20:00 America/New_York on *t*, PROVISIONAL D-003, inclusive):

> A value may influence the forecast for *t* **only if** `available_at_utc ≤ cutoff_utc(t)`. A derived value's `available_at_utc` is the **maximum** over all its inputs.

Under EDT the cutoff is `00:00Z` on the **next** UTC calendar date; under EST it is `01:00Z`. Off-by-one-day bugs live here.

## Targets (fixed by D-004, D-005, D-007; see audit §10)

- `R_{i,t} = ln(H/L)`. Target `R_{i,t+1}`.
- `G_{i,t} = |ln(O_{i,t} / C_{i,t−1})|`, where *t−1* is the issue's immediately preceding valid XNYS session, otherwise null.
- Threshold at origin *t*: the 227th smallest of the 252 most recent valid values with session ≤ *t*. Fewer than 252 → null.
- Event: `1[X_{t+1} > Q_t]`, strict. Ties → 0. A null threshold or target gives a null label.
- `target_session` = the next scheduled XNYS session as known at the cutoff. If it is not held, the forecast is withdrawn, not re-pointed.
- Store per label: `threshold_value`, `window_first_session`, `window_last_session`, `n_valid`.

Implement each target twice: once in Python and once in DuckDB SQL, written independently. They must agree on 100% of rows.

## Feature contract

Every feature has a registry entry in `configs/features/<group>.yaml` (PRD §7.4):

```yaml
- id: mkt_range_mean_20          # unique, snake_case, group prefix (mkt_, news_, ctx_, cal_)
  version: 1
  definition: "mean of R_{i,s} over the 20 most recent valid sessions s <= t"
  lookback_sessions: 20
  availability: "close of t; requires bar for t final by cutoff"
  min_periods: 20                # else null
  missing_policy: "null + mkt_range_mean_20_missing indicator"
  normalization: "none (log-scale input); model-level scaling fitted in-fold"
  interpretation: "recent typical intraday range"
```

Implementation rules:

- Rolling windows end **at t** (the session whose close precedes the cutoff), are counted in valid sessions, and are computed per `issue_id`, sorted by session.
- News joins are as-of. Assign each article to the first origin whose cutoff is at or after its `available_at_utc`:

  ```python
  # news sorted by available_at_utc; origins sorted by cutoff_utc
  pd.merge_asof(news, origins, left_on="available_at_utc", right_on="cutoff_utc",
                by="issue_id", direction="forward", allow_exact_matches=True)
  ```

  Then aggregate over the window `(cutoff(t−1), cutoff(t)]`. Never join on a calendar date.
- Use only Class A articles in the strict experiment. Class B is a separate, labelled experiment (D-013). Class C is never used.
- Price-level filters use as-of **unadjusted** prices. Back-adjusted levels embed future split information.

## Splits and fitting

- Partitions come from the frozen split file `configs/splits/<id>.yaml` and its hash. Never hand-type dates in code.
- All issues on a date share a partition. Keep a 1-session embargo between partitions.
- Anything that is **fitted** (scaler, imputer, encoder, feature selector, PCA, calibrator, EWMA λ, HAR coefficients) receives an explicit `fit_dates` range and asserts that every fit row's `origin_session` falls inside its permitted slice. On violation it raises `PointInTimeViolation`.
- Calibrators fit only on the calibration slice. Online calibration may use outcome *s* only if `target_session(s) < origin(t)` and the outcome was final by `cutoff(t)`.
- Never compute target or feature-target statistics on test rows before the pre-registered unlock.

## Mandatory leakage tests (`tests/pit/`)

| Test | Assertion |
|---|---|
| Truncation invariance | `features(full_data)[t] == features(data where available_at_utc ≤ cutoff(t))[t]` for sampled *t*, all features |
| Future perturbation | Multiply every value with `available_at_utc > cutoff(t)` by a random factor; features at *t* are unchanged |
| Boundary | An article at exactly `cutoff(t)` is in origin *t*; at `cutoff(t) + 1µs` it is in *t+1* |
| Placeholder | A `00:00:00` date-only record is never Class A, and never lands in the origin of its own date |
| DST | Correct `cutoff_utc` for dates on both sides of the March and November transitions |
| Calendar | `target_session` skips holidays and unscheduled closures (fixture list in the data-engineering skill) |
| Threshold window | The threshold for origin *t* never includes session *t+1*; recomputing after deleting all sessions > *t* gives the same value |
| Fit isolation | Every fitted object rejects fit rows outside its slice |
| Label shuffle | Shuffling train labels drops validation skill to baseline level (sanity check) |
| Config parity | Configurations A, B and C share an identical row-index hash per fold |

Write a new test whenever you add a feature group. Truncation and perturbation are parametrised over the registry, so new features are covered automatically, but only if they are registered.

## Validation procedure

1. `pytest tests/pit -q`. All pass. Paste the summary line.
2. Python vs SQL target agreement report: `n_rows`, `n_agree`, any disagreement keys.
3. Print, for one dated example per case (normal day, early close, DST boundary, post-holiday gap): origin, cutoff_utc, target_session, R, G, threshold, event. Hand-check them against the raw bars.
4. Confirm that no code path reads the test partition (grep for the split loader's `include_test=True`; only the unlock script may use it).

## Completion criteria

- [ ] Every new feature is in the registry with all fields.
- [ ] Leakage suite green, including the new features.
- [ ] Independent target implementations agree 100%.
- [ ] Fitted objects assert their fit window.
- [ ] No hard-coded dates, thresholds or windows outside config.
- [ ] Eligible-sample counts and exclusions reported (no test-period target statistics).
- [ ] Assumptions tagged. New choices recorded as PROPOSED in the decision log.

## Anti-patterns

- `rolling(...).mean()` without confirming that the window ends at *t* (not *t+1*) after the target shift.
- `df["y"] = df.groupby("issue_id")["R"].shift(-1)` followed by feature creation on the same frame without asserting column provenance.
- Fitting `StandardScaler` on the concatenation of all folds.
- Computing `np.percentile(R, 90)` over the whole history.
- Treating `published_at` as availability for sources that update articles after publication.
