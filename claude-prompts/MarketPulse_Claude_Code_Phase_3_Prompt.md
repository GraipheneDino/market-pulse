# Claude Code Execution Prompt — MarketPulse Phase 3

You are executing **MarketPulse Phase 3: Forecasting Dataset Construction**.

The authoritative product requirements are in `docs/PRD.md` (MarketPulse PRD v2.0). The Phase 3 implementation contract is `docs/PHASE_3_DATASET_CONSTRUCTION_SPECIFICATION.md`.

## First: inspect prerequisites

Before modifying code:

1. Inspect the repository structure and existing `CLAUDE.md`/skills.
2. Locate the actual Phase 1 feasibility report and gate decision.
3. Locate the actual Phase 2 data-engineering report and gate decision.
4. Inspect the real Phase 2 schemas, source snapshots, ingestion pipeline, validation outputs, and configuration.
5. Read the relevant decision log and identify approved providers, licensing constraints, timestamp classes, corporate-action policy, and data locations.

Do not assume Phase 1 or Phase 2 passed. Do not invent filenames, schemas, fields, data coverage, provider capabilities, or API results. If prerequisites are missing or a critical decision is unresolved, mark dependent work BLOCKED and report the exact evidence needed. You may implement isolated code/tests that do not depend on the missing input, but do not produce or certify affected datasets.

## Work mode

Use Plan Mode first. Present a concise implementation plan and list any blocking prerequisites. Then implement only the approved Phase 3 scope. Work incrementally, run tests after each major component, and preserve existing repository conventions.

## Required implementation sequence

### 1. Canonical forecasting samples and session mapping

Implement deterministic forecast-origin/target-session sample construction using the approved US exchange calendar. Use `America/New_York` and timezone-aware timestamps. Verify the proposed 8:00 PM ET cutoff against source finalization evidence. Do not use weekday arithmetic for trading sessions.

### 2. Target construction

Implement and independently test:

- `y_range_log = ln(split_adjusted_high / split_adjusted_low)`
- `y_range_pct = 100 * (exp(y_range_log) - 1)`
- `y_gap_signed_log = ln(split_adjusted_open / previous_session_split_adjusted_close)`
- `y_gap_abs_log = abs(y_gap_signed_log)`
- `y_gap_pct = 100 * (exp(y_gap_abs_log) - 1)`

Preserve raw price fields and corporate-action provenance. Follow the approved split-adjustment policy; do not dividend-adjust the primary gap label unless the decision log explicitly changes the specification. If split adjustments cannot be validated, block the affected target samples rather than guessing.

### 3. Event labels

Implement separate range and gap event labels using the trailing 90th percentile over the preceding 252 valid observations, ending at and including forecast origin. The target session must not enter its own threshold. Do not silently reduce the lookback. Persist threshold, observation count, window endpoints, quantile method, and policy version.

### 4. Market features

Implement only backward-looking features defined in the specification, using the completed forecast-origin session only where the source proves it was available by the cutoff. Use exchange-session windows. Do not forward-fill market prices, use centered windows, or fit population-level transformations over validation/test data.

### 5. News availability and features

Preserve original publication, first-observed, ingestion, source-date semantics, and cutoff timestamps separately.

Build separate feature views for:

- Verified observed-time news.
- Verified publication-time proxy news.
- FNSPID date-only lagged news, only if its timezone/date semantics and conservative lag policy passed Phase 1.
- Unverified/research-only news (descriptive only; excluded from predictive features).

Do not substitute current download time for historical first-observed time. Do not combine timestamp classes into one undifferentiated primary dataset. Distinguish zero eligible articles from missing provider coverage or ingestion failure. Keep duplicate and entity-mapping provenance.

If an NLP model is already approved, pin exact model/tokenizer revisions and cache by content/configuration hash. Do not introduce a new paid API or unapproved data source.

### 6. Dataset views

Build separate target datasets for range-continuous, gap-continuous, range-event, and gap-event tasks. Where eligible data exists, build market-only, news-only, and market-plus-news views. Also create a common-sample manifest to compare market-only and combined models on identical forecast origins.

### 7. Chronological split manifest

Read split dates from an approved experiment configuration. If not approved, create a template marked `UNFROZEN`; do not choose convenient dates and do not claim a final train/validation/calibration/test split. Keep all securities for one target session in the same partition.

### 8. Tests and reports

Implement unit, integration, and adversarial leakage tests. Include DST, exchange holidays, early closes, missing sessions, splits, ticker changes, future-dated news, future market bars, duplicate/conflicting bars, and insufficient history fixtures.

Produce all outputs required by the Phase 3 specification, including dataset cards, data dictionary, lineage manifests, coverage and exclusion reports, leakage audit, reproducibility evidence, and a gate decision.

## Engineering constraints

- Reuse the Phase 2 canonical schema and storage conventions unless a documented defect requires a change.
- Do not overwrite immutable raw data.
- Do not silently change source records or timestamp values.
- Do not fabricate data or successful tests.
- Do not expose API credentials.
- Use deterministic configurations and structured logs.
- Add type hints and clear error handling consistent with the repository.
- Keep raw labels/features separate from later model preprocessing.
- Do not train, tune, compare, or select models in Phase 3.
- Do not build the dashboard or prediction API in Phase 3.
- Do not claim news improves forecasts.

## Required final output

Create `docs/PHASE_3_GATE_DECISION.md` with:

- GO / CONDITIONAL GO / NO-GO.
- Separate decisions for market-only, verified-time news, publication-time-proxy news, and FNSPID date-lagged datasets.
- Actual source snapshot IDs and hashes.
- Actual dataset row counts and date coverage.
- Label distribution and event frequencies.
- Feature counts and missingness.
- News timestamp-class counts.
- Exclusion reasons.
- All unit, integration, and adversarial leakage test results.
- Rebuild/reproducibility evidence.
- Known limitations and unresolved issues.
- Exact prerequisites for Phase 4.

Stop after the Phase 3 gate decision. Do not start Phase 4 automatically.
