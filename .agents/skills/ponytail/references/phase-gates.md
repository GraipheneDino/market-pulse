# MarketPulse Phase Gates

Use this as a sequencing reference. The project phase checklist and specification remain the detailed source of truth.

| Phase | Gate | Minimum evidence |
|---|---|---|
| 0 | Prediction contract | Target, horizon, cutoff, universe, and intended use documented |
| 1 | Source feasibility | Representative API tests, coverage checks, pricing/terms review |
| 2 | Ingestion quality | Reproducible ingestion, provenance, completeness and duplicate reports |
| 3 | Label/feature validity | Target tests, timestamp audit, zero known leakage |
| 4 | Evaluation harness | Chronological splits, baselines, metric tests, reproducible run |
| 5 | Market-only model | Fold-level results, baseline comparison, error analysis |
| 6 | News integration | Point-in-time news joins, entity audit, market-only ablation |
| 7 | Reliability | Calibration, uncertainty, regime and shift analysis |
| 8 | Product interface | API/UI tests, stale/missing-data behavior, clear probability semantics |
| 9 | Release/monitoring | Reproducible deployment, runbook, monitoring and rollback plan |

## Gate decisions

- **Pass:** all hard requirements satisfied and evidence attached.
- **Conditional pass:** no known critical correctness issue; remaining bounded work is explicit.
- **Fail:** critical validity, reproducibility, or safety requirement is not met.

A zero-leakage gate means zero *known* leakage in the audited pipeline and test suite. It is not a mathematical proof that no leakage exists.
