# Phase 4 baseline model cards

These cards describe each baseline's definition, inputs, availability, assumptions and limitations. The cards describe design only. **Real-data results** (Track R, 2026-12-16) are in [PHASE_4_GATE_DECISION.md](../../PHASE_4_GATE_DECISION.md) and `reports/phase4/`. All settings were ACCEPTED (D-040, D-041) before any real fit in [`configs/baselines/baselines_v1.yaml`](../../../configs/baselines/baselines_v1.yaml). Code is in `src/marketpulse/baselines/`.

| Card | Task(s) | Fitted? |
|---|---|---|
| [C0 persistence](C0_persistence.md) | RANGE_CONT, GAP_CONT | No (deterministic) |
| [C1 trailing mean](C1_trailing_mean.md) | RANGE_CONT, GAP_CONT | No |
| [C2 trailing median](C2_trailing_median.md) | RANGE_CONT, GAP_CONT | No |
| [C3 EWMA](C3_ewma.md) | RANGE_CONT, GAP_CONT | No |
| [C4 HAR-inspired regression](C4_har_inspired.md) | RANGE_CONT, GAP_CONT | Yes (pooled OLS on training rows) |
| [E0 event frequency](E0_event_frequency.md) | RANGE_EVENT, GAP_EVENT | No |
| [E1 logistic regression](E1_logistic.md) | RANGE_EVENT, GAP_EVENT | Yes (L2 IRLS on training rows) |

**Omitted: GARCH** (spec §5.2, optional). A GARCH model forecasts conditional *return* variance. No mapping from that variance to `ln(H/L)` or `|ln(O/C_prev)|` has been specified or validated, so presenting it as a range or gap forecast would be unsupported. Disposition: omitted (D-043, ACCEPTED).

**Shared conventions:**

- Forecasts at origin *t* use only information at sessions ≤ *t*.
- Every missing forecast carries a reason code: `origin_value_missing`, `insufficient_history`, `singular_design`, `empty_training`, `all_missing`, `one_class_training`, or `partition_violation`.
- Magnitude forecasts are non-negative.
- No news features are used.
