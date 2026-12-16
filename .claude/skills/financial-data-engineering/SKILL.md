---
name: financial-data-engineering
description: MarketPulse data ingestion, FNSPID loading and auditing, market and news provider adapters, schema and OHLC validation, timestamp parsing and classification (Class A/B/C), XNYS calendar alignment, corporate actions, issue identity, deduplication, storage layers and snapshot manifests. Use whenever code or analysis reads, writes, cleans, validates or classifies raw or staged market or news data.
---

# Financial data engineering

## Before you start

1. Read the relevant entries in `docs/decisions/DECISION_LOG.md`. Typical ones: D-003 cutoff, D-006 adjustment, D-008 valid session, D-010 identity, D-011 calendar, D-012/D-013 timestamp classes, D-019 stack, D-022 providers, D-025 licence.
2. If a decision you need is UNRESOLVED, stop and report it. Do not pick a default.
3. Check `docs/planning/04_DATA_FEASIBILITY_PLAN.md` for the audit check IDs (N1–N13, P1–P6) you are implementing.

## Invariants

- **Raw is immutable.** Write raw snapshots once to `data/raw/<source>/<snapshot_id>/`. Write to a temp path, then rename atomically. Never edit them afterwards.
- **Preserve source fields verbatim.** Read every column as a string first. Parsed values go into **new** columns (`parsed_ts_utc`, `parse_status`), next to the original (`raw_date`).
- **Manifest for every snapshot** in `manifests/<source>/<snapshot_id>.json`, containing:
  - `source_id`, `snapshot_id`, `retrieved_at_utc`
  - `files: [{path, sha256, bytes, rows}]`
  - `request` (parameters, no secrets)
  - `licence_ref`
  - `code_version`
- **Row conservation.** `rows_in == rows_out + rows_quarantined`. Every quarantined row has a `reason_code`. Nothing is silently dropped.
- **Time.** Store UTC instants (`*_utc`) and convert to `America/New_York` only for session logic. Sessions come from the XNYS calendar wrapper in `core/`, never from weekday arithmetic.
- **Identity.** Join on `issue_id`, not `ticker`. Resolve tickers through `issue_symbol_history` as known at the relevant time.
- **No silent transformation.** No forward-fill, clipping, interpolation or timezone coercion without a config flag and a logged count.
- **Licence.** Never store article bodies anywhere a UI, log or report can reach them. Display only headline, publisher, timestamp and link.

## Procedures

### Ingesting a source

1. Implement an adapter that satisfies the `SourceAdapter` protocol: `fetch(request) -> RawSnapshot`. Credentials come only from `MARKETPULSE_*` env vars through the settings object.
2. Retry with exponential backoff on transient errors only. Raise `DataSourceError` with the HTTP status and request id on everything else.
3. Write the snapshot and manifest. Log `snapshot_written` with the row counts.
4. Stage the data: typed columns plus the preserved raw columns. Validate with a pandera schema plus semantic checks.

### FNSPID specifics

- The files are large (~29.6 GB). Use DuckDB `read_csv(..., all_varchar=true)` or another streamed read. Never load the full file into pandas.
- Preview values show `Date` like `"2020-05-22 00:00:00 UTC"`. Treat an exact `00:00:00` time as a **date-only placeholder candidate** until the audit proves otherwise. 00:00 UTC is exactly 20:00 EDT (the cutoff), so a misread placeholder lands on the inclusion boundary.
- The column set is only partially observed. Assert the actual header against the expected list, and fail on unknown or missing columns instead of guessing.
- Use the DST-signature test (data plan §A.4) to infer the effective timezone per publisher before Class A assignment.

### Timestamp classification

- Implement `classify(record, rules) -> (cls, reason_code, available_at_utc)` as a pure function. The rules come from `configs/timestamp_rules/<version>.yaml`.
- Class B: `available_at_utc = end of date D in America/New_York` (D-013).
- A record changes class only through a new rules version.

### Market data validation (minimum set)

| Check | Rule | Severity |
|---|---|---|
| OHLC order | `0 < L ≤ min(O,C)` and `max(O,C) ≤ H` | error → quarantine |
| Volume | `≥ 0`, numeric | error |
| Duplicate key | unique `(issue_id, session_date)` | error |
| Off-calendar | `session_date` is an XNYS session | error |
| Missing session | calendar session absent between the issue's first and last dates | warning, counted |
| Stale repeat | identical OHLCV on consecutive sessions | warning → excluded from valid sessions (D-008) |
| Split-like jump | `O_t / C_{t−1}` near {2, 3, 1.5, 0.5, 1/3, …} | warning; cross-check against corporate actions |

### Corporate actions

Apply the D-006 basis.

- Range uses same-day raw H and L.
- Gap uses split-adjusted, dividend-unadjusted prices.
- Price-level filters use as-of unadjusted prices.
- Keep both the raw and the adjusted columns.

## Validation procedure (run before declaring work done)

1. `pytest tests/unit tests/integration -q`. All tests pass, and the output is quoted in your report.
2. Every new check has a fixture in `tests/fixtures/` that **triggers** it, plus a test asserting the trigger.
3. Row-conservation assertion test for every stage you touched.
4. Rebuild determinism: running the stage twice on the same snapshot gives identical output hashes.
5. Calendar fixtures: 2001-09-11 to 14 closed; 2004-06-11, 2007-01-02, 2012-10-29 to 30, 2018-12-05 and 2025-01-09 closed; known early closes flagged.
6. DST tests: the cutoff UTC for a date in EDT and in EST, and on each side of a transition.
7. `mypy --strict src/` and `ruff check` are clean for the touched modules.

## Completion criteria

- [ ] The manifest exists and its hashes verify.
- [ ] The validation report lists every check with `n_failed / n_total`.
- [ ] No raw field is modified (round-trip test).
- [ ] Every exclusion has a reason code and a count.
- [ ] No secrets or article bodies in code, logs, fixtures or reports.
- [ ] Assumptions are listed with tags. Any new decision is added to the decision log as PROPOSED.
- [ ] Limitations are documented, e.g. "Class A validated on a sample of N per stratum".

## Anti-patterns

- `pd.to_datetime(col, utc=True)` applied directly to a raw column that is then overwritten.
- `df.dropna()` or `df.drop_duplicates()` without logging counts and reasons.
- `date + BDay(1)` to find the next session.
- Joining news to prices on calendar date.
- Assuming a provider feature exists because an endpoint name suggests it.
