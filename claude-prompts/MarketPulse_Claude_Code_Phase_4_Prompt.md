# Claude Code Execution Prompt: MarketPulse Phase 4 — Statistical Baselines

You are acting as MarketPulse's quantitative research engineer and senior ML engineer. Execute Phase 4 strictly according to:

- `PRD.md`
- `docs/PHASE_3_GATE_DECISION.md`
- `docs/decisions/DECISION_LOG.md`
- `docs/PHASE_3_DATA_DICTIONARY.md`
- `docs/PHASE_3_DATASET_CARD.md`
- `docs/PHASE_3_LEAKAGE_AUDIT.md`
- `MarketPulse_Phase_4_Statistical_Baselines_Specification_v1.0.md`

First inspect the current local repository. Paths may have changed; locate the actual files rather than assuming the list is complete. Follow `CLAUDE.md` and existing project conventions.

## Operating mode

1. Begin in Plan Mode.
2. Inspect actual local status, tests, gate decisions, data files, accepted decisions, configs, and existing interfaces.
3. Produce a concise preflight report before modifying code.
4. Do not ask the user to repeat information already recorded in the repository.
5. Do not fabricate provider results, dataset counts, licensing permissions, or model metrics.

## Mandatory hard gate

Before fitting any model on real data, verify:

- Phase 2 gate is explicitly GO for the applicable research-data track.
- Canonical Phase 2 outputs satisfy the Phase 3 input contracts.
- Phase 3 has been rerun against real inputs, not synthetic fixtures.
- The Phase 3 gate explicitly approves real market-only continuous and event views.
- Real dataset manifests, hashes, row counts, date coverage, security coverage, target distributions, missingness, exclusions, and leakage results exist.
- D-000, D-014, D-034, remaining D-015 boundaries, and D-017 are resolved as applicable.
- The final test boundary is frozen and untouched.
- Git/source revision is available.

If any critical gate fails or is unresolved:

- Do not fit statistical baselines on real data.
- Do not use synthetic results as performance evidence.
- Write/update `docs/PHASE_4_PRECHECK_REPORT.md` with PASS / FAIL / BLOCKED / NEEDS REVIEW for every prerequisite.
- You may add isolated unit tests for baseline functions using deterministic synthetic arrays, if that does not imply real-data execution.
- Do not start Phase 5.
- Produce a NO-GO decision and stop.

## If gates pass, implement Phase 4 only

### A. Continuous targets

Implement separately for intraday range and overnight gap:

- C0 persistence.
- C1 trailing means (approved windows).
- C2 trailing medians (approved windows).
- C3 EWMA (predeclared decay settings).
- C4 HAR-inspired daily/weekly/monthly regression on the range/gap target. Do not call this HAR-RV.

Treat GARCH as optional. Only include it if you can justify and validate a mapping from conditional return variance to the exact target. Do not present conditional variance as a direct high-low range or overnight-gap forecast.

### B. Event probability targets

Implement separately for range-event and gap-event:

- E0 historical event frequency, including an explicitly configured smoothed estimator.
- E1 low-complexity market-only logistic regression using a predeclared feature subset.

No news features are permitted in Phase 4.

### C. Evaluation

Use only the frozen chronological split manifest and approved rolling-origin/refit schedule. Keep securities from the same origin date in the same partition. Fit every transform and estimator on eligible past training observations only. The final test set is evaluation-only.

Continuous metrics: MAE primary, RMSE secondary, plus per-security, macro-average, pooled, counts, and coverage.

Event metrics: Brier, log loss, PR-AUC, and ROC-AUC where defined; report prevalence and class counts. Threshold-dependent metrics may use only a validation-selected threshold.

Compare models on common rows and disclose each model's total coverage. Preserve paired errors and use dependence-aware uncertainty estimates when feasible. Apply D-017 only if accepted.

### D. Engineering quality

- Follow existing package and CLI structure.
- Use versioned configuration; do not hardcode mutable research choices.
- Add type hints, clear interfaces, reason codes, and structured logging.
- Add unit, integration, chronology, and adversarial leakage tests.
- Record source revision, dataset/config/split hashes, model settings, dependency versions, date ranges, commands, and output hashes.
- Keep restricted/raw data and credentials out of Git.
- Preserve existing behavior unless a justified, tested change is necessary.

### E. Deliverables

Produce:

- Baseline implementations for all four task IDs.
- Versioned configurations.
- CLI integration.
- Tests.
- Reproducible run manifests.
- Continuous and event metrics reports.
- Per-security diagnostics and forecast error files.
- Model cards.
- `docs/PHASE_4_GATE_DECISION.md`.

Use the output structure in the Phase 4 specification unless the repository already has an established equivalent.

## Stop conditions

Stop and report rather than guessing if:

- A required input is missing or uncertified.
- A decision log item is unresolved.
- Dataset partitions are not frozen.
- A target/feature contract conflicts with the specification.
- Licensing does not permit the proposed operation.
- There are insufficient valid observations for a required baseline.
- The model implementation cannot preserve temporal correctness.

## Final report

The final gate decision must be GO, CONDITIONAL GO, or NO-GO, with evidence. A GO does not require the baselines to beat persistence. It requires a valid, reproducible statistical benchmark. Report negative or inconclusive results honestly.

Do not automatically begin Phase 5.
