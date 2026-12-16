# Claude Code Task: MarketPulse Data Feasibility Audit

You are executing **Phase 1: Data Feasibility** for MarketPulse. Read these project documents first:

- `docs/PRD.md`
- `docs/MARKETPULSE_DATA_FEASIBILITY_ASSESSMENT.md` (copy the supplied feasibility report here)

Do not train forecasting models and do not build the dashboard during this task.

## Mission

Establish whether the selected data sources can support the two MarketPulse targets and the intended historical/current news workflows:

1. Next-session intraday range: `ln(high / low)`.
2. Next-session overnight gap magnitude: `abs(ln(next_open / previous_close))`.

FNSPID is mandatory and must be ingested and audited. It must not be treated as strict same-session point-in-time news where timestamp precision is missing.

## Required work

### 1. Inspect source files safely

- Record source URL, version/revision, retrieval time, file size, and SHA-256 hash.
- Inspect archive contents before full extraction.
- Never execute untrusted code from the dataset repository.
- Do not load the entire dataset into memory by default.
- Use streaming/chunked processing with Polars or DuckDB where appropriate.
- Preserve raw files as read-only inputs.

### 2. FNSPID news audit

Profile:

- `Date`, `Article_title`, `Stock_symbol`, `Url`, `Publisher`, `Author`, `Article`, and summary fields.
- Null and duplicate rates.
- Timestamp classes: exact clock time, midnight placeholder/date-only, malformed, missing.
- Publisher and ticker coverage by year.
- Article-body and summary completeness by year and publisher.
- Exact and near-duplicate headline/article groups.

Do not interpret `00:00:00` as a verified publication time without evidence.

Write `reports/FNSPID_AUDIT_REPORT.md` and machine-readable CSV/JSON summaries.

### 3. FNSPID price audit

Verify that raw price files contain usable daily OHLCV fields. By ticker and year, report:

- Row counts, first/last date, duplicate sessions, missing sessions, nulls.
- Positive-price and positive-volume checks.
- `high >= max(open, close)`.
- `low <= min(open, close)`.
- `high >= low`.
- Corporate-action anomalies, split adjustments, dividend dates, symbol changes and delisting issues where identifiable.

Do not assume the dataset is adjusted correctly merely because it has an adjusted-close field.

Write `reports/FNSPID_PRICE_AUDIT.md`.

### 4. External provider smoke test

Evaluate Massive first using the free/basic access available to the project. Do not purchase a paid plan automatically.

Test a small pilot universe across multiple dates:

- Daily OHLC aggregate endpoint.
- Corporate-action endpoints.
- Ticker reference data.
- Historical ticker-news endpoint.
- News pagination and historical filtering.

Record the exact request, response schema, status, request time, and source timestamps. Do not log or commit API keys.

Measure news density by ticker/month and field completeness for `published_utc`, title, description, publisher, ticker tags, keywords and sentiment insights.

If Massive access or usage rights are not sufficient, document the blocker and compare Tiingo, Alpaca, and Alpha Vantage based on official documentation. Do not assume any provider permits public redistribution.

Write `reports/MARKET_DATA_PROVIDER_COMPARISON.md` and `reports/NEWS_TIMESTAMP_AUDIT.md`.

### 5. First-observed timestamp feasibility

Design a polling test for the live news endpoint. Every received article must store:

- `provider_published_at`
- `first_observed_at`
- `ingested_at`
- `provider_id`
- `article_id`
- `forecast_cutoff_at`

The provider publishes hourly update information; test the actual delay across multiple after-close sessions. Do not assume an 8:00 PM ET cutoff is complete until measured.

For historical news, explicitly distinguish source-reported publication time from first availability to the provider or MarketPulse.

### 6. Cross-provider price reconciliation

For overlapping symbols and dates, compare FNSPID against Massive:

- Open, High, Low, Close and Volume differences.
- Adjusted versus unadjusted price conventions.
- Missing dates.
- Corporate-action mismatch.

Do not concatenate price sources before this report is complete.

Write `reports/PRICE_DATA_RECONCILIATION.md`.

### 7. Licensing review register

For every provider, record separate permissions/uncertainties for:

- API access.
- Local storage and caching.
- Model training.
- Display inside a private dashboard.
- Display inside a public dashboard.
- Redistribution of raw records.
- Redistribution of derived features or embeddings.

Do not make legal conclusions beyond the provider's explicit published terms. Flag ambiguous terms for written provider clarification.

### 8. Final gate decision

Write `reports/DATA_SOURCE_DECISION_LOG.md` with:

- Pass / conditional / fail for each data gate.
- Measured evidence.
- Unresolved risks.
- Selected primary source for each data type.
- Required cut-off or lag changes.
- Whether model development is permitted to begin.

## Engineering standards

- Python type hints and clear module boundaries.
- Configuration via environment variables or `.env` excluded from Git.
- Never write API secrets to logs.
- Deterministic audit outputs where possible.
- Unit tests for parsing, timestamp classification, OHLC validation, corporate-action handling, and deduplication.
- Store all timestamps in UTC and derive ET using `America/New_York`.
- Do not forward-fill OHLC prices to manufacture missing sessions.
- Never treat an absent news article as neutral sentiment.
- Never turn date-only timestamps into exact times.
- Do not train a model during this phase.

## Completion criteria

This task is complete only when the reports and machine-readable audit outputs exist, source provenance is documented, both target labels can be constructed from valid data, and every unresolved timestamp/licensing issue is clearly recorded.

If a critical gate fails, recommend the narrowest honest product mode (for example, historical replay only) rather than proceeding with an invalid assumption.
