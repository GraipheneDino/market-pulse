# 02 · Architecture proposal

**Status:** PROPOSED (2026-12-16). The component list follows PRD §12.1 (**REQ**). The technology choices are proposals tracked in the [decision log](../decisions/DECISION_LOG.md).

## 1. Design principles

1. **One time model.** Every record carries UTC instants (`*_utc`). The market clock is `America/New_York`. Sessions come from a validated XNYS calendar (D-011), never from weekday arithmetic.
2. **One availability contract.** A value may feed the forecast for origin *t* only if `available_at_utc ≤ cutoff_utc(t)` (inclusive, D-003). Every derived row inherits the **maximum** `available_at_utc` of its inputs.
3. **Immutable raw data.** Source fields are stored byte-faithfully. Normalisation adds columns and never overwrites them (PRD §6.3 **REQ**).
4. **Separate targets.** Range and gap share infrastructure only. Datasets, models, metrics and UI cards are target-specific (PRD §4.3 **REQ**).
5. **Pure transforms, explicit side effects.** Feature, target and metric functions are pure and deterministic. All input and output goes through storage adapters that record manifests.
6. **Fail loudly.** Typed exceptions per layer. No silent fill, clip or drop: every row exclusion is counted and logged with a reason code.
7. **The same code for history and live.** Mode A (replay) and Mode B (current) run the same feature, target and inference code. Only the source adapters and the scheduler differ.

## 2. Data flow

```text
 SOURCES            INGEST & VALIDATE          CURATE                 MODEL                     SERVE
 ───────            ─────────────────          ──────                 ─────                     ─────
 FNSPID news ──┐
 FNSPID prices ┼─► raw snapshot ──► schema ──► timestamp     ──► features ─┐
 Provider bars ┤   (immutable,      checks      classification   (market,   ├─► target-specific ─► baselines / ML ─► calibration ─► registry ─► inference ─► prediction ─► API ─► dashboard
 Provider news ┘    manifest)                   dedup, identity  news)      │   datasets + splits                     / quantiles                  store
                                                calendar align              │
                                                                  targets ──┘
                                                                  (range, gap,
                                                                   events)
                                     ▲                                                                                                                                         │
                                     └──────────────────────────── monitoring (freshness, drift, errors, calibration) ◄─────────────────────────────────────────────────────┘
```

## 3. Cross-cutting contracts

### 3.1 Identity

`issue_id` (stable, e.g. `MP-US-0001`, inherited from the Phase 0 roster) is the primary key. `ticker` is a time-varying attribute held in an `issue_symbol_history` table with `valid_from` / `valid_to` and `known_at_utc`. A recycled ticker never inherits another issuer's history (D-010).

### 3.2 Time

| Field | Meaning |
|---|---|
| `session_date` | XNYS session date (local) |
| `origin_session` | Session *t* whose close precedes the cutoff |
| `cutoff_utc` | `20:00:00 America/New_York` on `origin_session`, converted to UTC (PROVISIONAL, D-003). Note: this is the **next UTC calendar day** (00:00Z under EDT, 01:00Z under EST). |
| `target_session` | Next scheduled XNYS session after `origin_session`, as known at the cutoff |
| `published_at_utc` | Source publication time, if precise |
| `first_seen_at_utc` | First observation by any collector we control or trust |
| `retrieved_at_utc` | When our collector fetched it |
| `available_at_utc` | Derived. The conservative instant from which the record may be used (see the [data plan §A.5](04_DATA_FEASIBILITY_PLAN.md)). |

### 3.3 Forecast status (resolves PRD §13.2 ambiguity A-11)

| Status | Rule |
|---|---|
| **Valid** | All required inputs are present and fresh at the cutoff, every validation check passes, the issue is in the validated universe, and the model is registered with a completed evaluation |
| **Degraded** | A forecast is computable but at least one warning applies: stale input within tolerance, minimum history met but under the preferred amount, out-of-validated-universe issue, news source outage (market-only fallback), drift alarm active, early-close origin. Reason codes are always listed. |
| **Unavailable** | Any required input is missing, OHLC validation fails, below minimum history, target session unbound, model unregistered, or the cutoff has passed without a complete input set. No number is displayed. |

### 3.4 Logging and errors

- Structured JSON logs carry `run_id`, `component`, `issue_id`, `origin_session`, `event` and `reason_code`.
- Exception hierarchy: `MarketPulseError` → `DataSourceError`, `ValidationError`, `PointInTimeViolation`, `CalendarError`, `ConfigError`, `ModelError`.
- `PointInTimeViolation` is never caught and suppressed.

## 4. Components

Each component lists its purpose, inputs and outputs, acceptance criteria, tests and known limitations. Interface sketches are illustrative signatures, not code to copy.

### 4.1 Data ingestion (shared framework)

- **Purpose:** Fetch or load source data into immutable raw snapshots.
- **Responsibilities:**
  - Source adapters.
  - Rate limiting and retries.
  - Writing the snapshot plus a manifest: `source_id`, `snapshot_id`, `retrieved_at_utc`, file SHA-256, row counts, request parameters, licence reference.
- **Interface:** `SourceAdapter.fetch(request) -> RawSnapshot`, `SnapshotStore.write(snapshot) -> Manifest`.
- **Acceptance:**
  - Re-running a load on identical input yields an identical hash.
  - Snapshots are never mutated.
  - A partial failure leaves no half-written snapshot (write to temp, then atomic rename).
- **Tests:** Unit tests for manifest hashing and atomic writes. Integration test with a recorded fixture response.
- **Limitations:** Live API responses are not reproducible. Only the stored snapshot is.

### 4.2 FNSPID ingestion and audit

- **Purpose:** Load FNSPID news and prices with original fields intact, then produce the audit (PRD §6.3 **REQ**).
- **Responsibilities:**
  - Streamed CSV and zip reads (29.6 GB; DuckDB `read_csv` with every column typed as string first).
  - Preserve the `Date` string verbatim as `raw_date`.
  - Parse into `parsed_ts_utc` plus `parse_status`.
  - Compute audit statistics.
- **Outputs:**
  - `raw/fnspid/<snapshot>/…` (verbatim).
  - `staged/fnspid_news`.
  - `staged/fnspid_prices`.
  - `reports/audits/fnspid/AUDIT_<snapshot>.md` with counts and percentages per check and per classification.
- **Acceptance:**
  - 100% of rows are accounted for (loaded + rejected-with-reason = source rows).
  - The raw date string round-trips.
  - Every check in the [data plan §A.3](04_DATA_FEASIBILITY_PLAN.md) reports a count.
- **Tests:**
  - Fixture CSV with malformed rows, Cyrillic text (seen in the HF viewer error) and placeholder midnights.
  - Row-conservation test.
- **Limitations:** Publication-time verification is only possible on a sample.

### 4.3 Current market-data ingestion (Mode B)

- **Purpose:** Daily OHLCV for the watchlist and the research universe, with `source_timestamp` and `ingestion_timestamp` (PRD §6.4 **REQ**).
- **Responsibilities:**
  - Provider adapter.
  - Corporate-action feed.
  - Record when each bar was **final**, i.e. not revised after retrieval.
- **Acceptance:** A bar for session *t* that is retrieved after the cutoff is marked `late` and is not used for origin *t*.
- **Blocked by:** D-022 (provider). **No implementation before provider selection.**

### 4.4 Financial news ingestion (Mode B)

- **Purpose:** Current news with publication timestamps, ticker associations and our own `first_seen_at_utc` from polling.
- **Acceptance:**
  - `first_seen_at_utc` is recorded by our collector for every record.
  - Records whose published time is later than first-seen are flagged.
- **Blocked by:** D-022.

### 4.5 Data validation

- **Purpose:** Schema and semantic checks on each staged table.
- **Tooling:** Pandera schemas (PROPOSED) plus custom checks.
- **Checks:**
  - Market: OHLC validity (`L ≤ min(O,C)`, `H ≥ max(O,C)`, `L > 0`), duplicate `(issue_id, session_date)`, sessions not on the calendar, missing calendar sessions, stale repeats (identical OHLCV on consecutive days), extreme jumps that coincide with corporate actions.
  - News: required fields, duplicate IDs, timestamp parse status, future-dated records (published after retrieval).
- **Output:** `validation_report` rows `(table, check_id, severity, n_failed, n_total, sample_keys)`. Failing rows are quarantined, never deleted.
- **Acceptance:** Every check has a fixture that triggers it. Severity `error` blocks downstream jobs.

### 4.6 Timestamp classification

- **Purpose:** Assign news records to Class A, B or C (PRD §6.2 **REQ**) using rules versioned in config.
- **Interface:** `classify(record, rules: TimestampRules) -> (cls, reason_code, available_at_utc)`.
- **Acceptance:**
  - Rules are deterministic and versioned.
  - Reclassification only happens through a new rules version plus a decision-log entry.
  - Per-class counts are reproducible to the row.
- **Limitations:** Class A depends on sample-based validation per publisher and period ([data plan §A.5](04_DATA_FEASIBILITY_PLAN.md)).

### 4.7 Storage

- **PROPOSED (D-019):**
  - Parquet files partitioned by source, snapshot and year.
  - DuckDB for query and as-of joins.
  - Small JSON manifests tracked in Git.
  - No PostgreSQL until Mode B needs concurrent writes or multi-user state.
- **Layers:** `raw` → `staged` → `curated` → `features` / `labels` → `datasets` → `predictions`.
- **Acceptance:**
  - Every non-raw table records its input manifests and code version.
  - Any table can be rebuilt from raw plus code plus config.

### 4.8 News processing

- **Purpose:** Deduplicate, score relevance, then extract sentiment and embeddings.
- **Stages:**
  1. Exact dedup (normalised headline + URL hash).
  2. Near-dedup (MinHash or char-shingle Jaccard; threshold D-030, set on a labelled sample).
  3. `duplicate_group_id`.
  4. Ticker relevance (mention in headline, then body; number of tickers on the article).
  5. FinBERT sentiment on headlines (PROVISIONAL D-023).
  6. Embeddings, deferred until simpler features are evaluated (PRD §7.2 **REQ**).
- **Acceptance:**
  - Dedup precision and recall measured on a hand-labelled sample of at least 300 pairs (proposed size).
  - The model checkpoint is pinned by revision hash.
  - Inference is deterministic, verified by repeat runs.
- **Limitations:** Sentiment is a model output, not ground truth.

### 4.9 Feature engineering

- **Purpose:** Market and news features per `(issue_id, origin_session)`.
- **Contract:** Each feature has a registry entry with id, formula, window, availability rule, missing policy, normalisation and interpretation (PRD §7.4 **REQ**; format in the [point-in-time-ml skill](../../.claude/skills/point-in-time-ml/SKILL.md)).
- **Acceptance:** The truncation-invariance and future-perturbation tests pass for every feature (see the skill).

### 4.10 Target generation

- **Purpose:** `intraday_range_next_session`, `overnight_gap_next_session` and the two event labels, plus the frozen threshold value and its window recorded per label.
- **Acceptance:**
  - Hand-computed fixtures match exactly.
  - Two independent implementations (Python and DuckDB SQL) agree on 100% of rows. This continues the Phase 0 practice.
  - The threshold uses only sessions ≤ origin.

### 4.11 Statistical forecasting

- **Models:** Persistence, rolling mean and median, EWMA, HAR-style, logistic event baseline, and optional GARCH reference (PRD §8.2 **REQ**). Definitions are in the [research plan §4](05_RESEARCH_IMPLEMENTATION_PLAN.md).
- **Acceptance:**
  - Each baseline reproduces a hand-calculated fixture.
  - Fitted parameters use only training-fold rows.

### 4.12 Machine learning and multimodal integration

- **Models:** Regularised linear, Random Forest, LightGBM, XGBoost (PRD §8.3). Configurations A (market-only), B (news-only) and C (market + news), using identical rows and folds (PRD §8.4 **REQ**).
- **Fusion:** Early fusion. Concatenate the market and news feature vectors, with explicit `news_count = 0` and missing-indicator columns. Late fusion or stacking only if pre-registered.
- **Acceptance:**
  - Configurations A, B and C share a row index hash per fold.
  - Seeds and configs are recorded.
  - Refitting with the same seed reproduces predictions to within a set tolerance.

### 4.13 Calibration and uncertainty

- **Responsibilities:**
  - Event probability calibration (Platt and isotonic) fitted on the calibration slice only.
  - Quantile models (P50, P90) with crossing repair (sort per row, logged).
  - Optional adaptive conformal adjustment run strictly online (D-028).
- **Acceptance:** Calibration-fit rows are disjoint from evaluation rows (asserted). The coherence policy (D-024) is applied before serving.

### 4.14 Model registry

- **Content per entry:** Model id, version, target, training period, feature set version, dataset manifest hash, evaluation report link, calibration config, known limitations (PRD §12.4 **REQ**).
- **Tooling:** MLflow with a local SQLite backend from Phase 4 (PROPOSED, D-020).
- **Acceptance:** Every served prediction resolves to exactly one registry entry.

### 4.15 Inference and prediction store

- **Purpose:** Produce one prediction record per `(issue_id, origin_session, target, model_version)`. Fields:
  - `cutoff_utc`, `generated_at_utc`, `target_session`.
  - `p50`, `p90`, `event_prob`.
  - `status`, `reason_codes`.
  - Input manifest hashes, `news_ids_used`.
- **Mode B:** The prediction log is append-only and written **before** the target session opens. Each record is hashed into a chain so that it is provably not written after the fact.
- **Acceptance:**
  - `generated_at_utc ≤ next open` for every Mode B record.
  - Replay of the same origin reproduces the same record bit-for-bit.

### 4.16 Prediction API

- **Stack:** FastAPI, read-only, over the prediction store. Endpoints follow PRD §12.5 and are versioned under `/api/v1`.
- **Responses:** Always include `mode` (`historical_replay` | `current` | `demo`), `as_of`, `status` and `reason_codes`.
- **Acceptance:**
  - Contract tests per endpoint (schema validated).
  - Replay endpoints never return rows with `available_at_utc > as_of`.
  - A health endpoint reports freshness per source.

### 4.17 Dashboard

- **Stack:** Streamlit, consuming the API, not the database directly, so the API is exercised (PROPOSED, D-021).
- **Pages:** Overview, Equity detail (risk cards, history, news, reliability), Watchlist, Historical replay, Model reliability (PRD §11 **REQ**).
- **Rules:**
  - Separate range and gap cards.
  - No composite confidence score.
  - A mode banner on every page.
  - News marked `used_in_forecast` or `context_only`.
- **Acceptance:** UI tests on stubbed API responses that cover Valid, Degraded and Unavailable. A replay page test confirms no post-`as_of` items appear.

### 4.18 Monitoring

- **Signals:** Ingestion failures, staleness per source, missing forecasts, feature drift (PSI per feature against the training reference), forecast distribution drift, realised error, rolling calibration, model-version changes (PRD §13.5 **REQ**).
- **Output:** A daily monitoring report plus status reason codes fed back into §3.3.
- **Acceptance:** Each alarm has a synthetic trigger test.

## 5. Mode separation (PRD §14)

| Aspect | Mode A: Historical research | Mode B: Current |
|---|---|---|
| Sources | FNSPID plus a historical price source | Selected providers (D-022) |
| Scheduler | None (batch) | Daily job at cutoff, with a delivery deadline before the next open |
| Prediction store | Rebuilt per model version | Append-only, hash-chained |
| UI banner | "Historical replay — not a current forecast" | "Current forecast", or "Demonstration" if the gate fails |
| Gate | — | Live only after the D-022 provider evidence plus a passing validation run |

## 6. Build order

The dependency-ordered build order is in the [implementation checklist](07_IMPLEMENTATION_CHECKLIST.md). The critical path is:

repo recovery → calendar + identity + time contract → FNSPID ingest + audit → classification → targets → market features → baselines → market-only ML → news features → multimodal → calibration → API → dashboard → Mode B.
