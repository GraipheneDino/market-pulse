# MarketPulse — Phase 3: Forecasting Dataset Construction

**Document:** Technical Specification and Execution Contract  
**Version:** 1.0  
**Project:** MarketPulse PRD v2.0  
**Phase:** 3 — Forecasting Dataset Construction  
**Status:** Proposed execution specification; dependent on Phase 1 and Phase 2 gate evidence  
**Primary market:** US-listed equities  
**Forecast origin:** After the regular US session, proposed cutoff 8:00 PM America/New_York  
**Forecast horizon:** Next eligible regular trading session

---

## 1. Purpose

Phase 3 converts validated, versioned Phase 2 data into leakage-controlled forecasting datasets for MarketPulse's two primary targets:

1. **Next-session intraday range magnitude**.
2. **Next-session overnight gap magnitude**.

For each target, Phase 3 must construct continuous labels and a separately defined unusual-event label. It must create comparable market-only, news-only, and market-plus-news feature views, preserve article and market-data provenance, and produce automated point-in-time and leakage checks.

Phase 3 is a dataset-construction phase. It does **not** train or select forecasting models, perform calibration, deploy the dashboard, or claim that news improves prediction. Those activities belong to later phases.

## 2. Non-negotiable prerequisite and stop conditions

Before implementation, inspect the repository and locate the actual outputs from Phases 1 and 2. Do not infer that a phase passed because a document exists.

Required evidence:

- Phase 1 data-feasibility report and gate decision.
- FNSPID audit output and timestamp-classification policy.
- Data-source and licensing decisions.
- Phase 2 implementation report and gate decision.
- Actual canonical schemas, ingestion scripts, validation reports, and curated data locations.
- Approved provider/source allowlist and credentials configuration, where applicable.

If an item is missing, inspect the repository for the actual equivalent. If it cannot be found, mark the dependent work **BLOCKED** and report exactly what is missing. Do not invent a gate pass, data path, provider capability, license permission, timestamp field, or successful ingestion result.

Do not weaken a Phase 1 or Phase 2 rule to make Phase 3 pass. Any proposed change must be recorded in the decision log and approved before it affects primary datasets.

## 3. Scope

### 3.1 In scope

- Forecast-origin and target-session indexing.
- Exchange-calendar-aware next-session mapping.
- Intraday-range and overnight-gap continuous labels.
- Range-event and gap-event labels.
- Historical rolling event thresholds.
- Market feature construction.
- News feature construction under explicit availability classes.
- FNSPID date-only conservative-lag experiment, only when date semantics are validated.
- Market-only, news-only, and combined dataset views.
- Data-quality and sample-eligibility flags.
- Chronological split manifest generation from approved configuration.
- Feature dictionary, dataset cards, lineage manifests, label summaries, exclusion reports, and leakage tests.
- Deterministic rebuilds from the same versioned source data and configuration.

### 3.2 Out of scope

- Model training, tuning, or selection.
- Performance claims or claims of incremental news value.
- Probability calibration or conformal prediction.
- Trading strategies, portfolio optimization, or trade recommendations.
- Dashboard and production API implementation.
- Live inference scheduling.
- Automatic retraining.

## 4. Canonical forecasting sample

One row represents one security at one forecast origin.

Required canonical identifiers:

| Field | Meaning |
|---|---|
| `sample_id` | Deterministic unique sample identifier |
| `security_id` | Stable security identifier, not ticker alone |
| `ticker` | Ticker valid for the relevant effective date |
| `forecast_origin_session` | US exchange session whose close has completed |
| `forecast_cutoff_at` | Timezone-aware cutoff timestamp in UTC |
| `target_session` | Next eligible regular trading session |
| `target_session_open_at` | Target session opening timestamp |
| `target_session_close_at` | Target session closing timestamp |
| `dataset_version` | Version of constructed dataset |
| `source_snapshot_id` | Version/manifest of source data |

The sample key is `(security_id, forecast_origin_session, target_session, target_definition_version)`. Ticker changes must not create duplicate or disconnected identities when a stable security identifier is available.

### 4.1 Forecast cutoff

The PRD proposes 8:00 PM `America/New_York`. Use the IANA timezone database; never hard-code a fixed UTC offset. Convert and persist the cutoff in UTC while retaining the original timezone and local cutoff in metadata.

A sample is eligible only if the forecast-origin session's required daily bar was finalized and available by the cutoff. Phase 3 must verify this assumption against provider timestamps and Phase 2 source contracts. If source finalization cannot be verified, record that limitation and do not represent the data as observed at the exact cutoff.

### 4.2 Target-session mapping

Use the approved US exchange calendar from Phase 2. `target_session` is the next eligible regular session after `forecast_origin_session`, not simply the next calendar day or weekday. Correctly handle weekends, exchange holidays, early closes, and daylight-saving transitions.

No sample may be created where the next session cannot be determined reliably.

## 5. Target definitions

All target calculations must use internally consistent OHLC price bases. Never combine split-adjusted close with raw open/high/low without a documented transformation.

### 5.1 Corporate-action price policy

Preserve raw provider prices and corporate-action records. For target construction, create or consume a consistent **split-adjusted, not dividend-adjusted** OHLC series, with the adjustment factor and its convention documented. This removes artificial price discontinuities caused by stock splits while retaining cash-dividend ex-date price gaps as market-observed gap events. Add explicit split, dividend, and other corporate-action flags to the label metadata and potential feature set.

If Phase 2 cannot provide reliable split adjustment factors or a verified provider-adjustment convention, do not silently fall back to adjusted-close-only data. Mark affected labels ineligible or BLOCKED and request a decision.

The range ratio is invariant to a common multiplicative split factor within one session, but the consistent price basis remains required for traceability. The overnight gap requires consistent split adjustment across the previous close and next open.

### 5.2 Target A: intraday range magnitude

For target session `s`:

\[
R_s = \ln\left(\frac{H_s^{split}}{L_s^{split}}\right)
\]

where `H_split` and `L_split` are split-adjusted target-session high and low.

Persist:

- `y_range_log = R_s` (primary continuous target).
- `y_range_pct = 100 * (exp(R_s) - 1)` (interpretable realized high-low percentage range).

`y_range_pct` is a transformed realized label, not necessarily the expected percentage range corresponding to a future mean log-range prediction. Future model output transformations must account for whether the model predicts a mean, median, or full distribution.

### 5.3 Target B: overnight gap magnitude

For target session `s`, where `p(s)` is the immediately preceding eligible regular session:

\[
g_s = \ln\left(\frac{O_s^{split}}{C_{p(s)}^{split}}\right)
\]

\[
G_s = |g_s|
\]

Persist:

- `y_gap_signed_log = g_s` (diagnostic label; direction is not a primary objective).
- `y_gap_abs_log = G_s` (primary continuous target).
- `y_gap_pct = 100 * (exp(G_s) - 1)` (interpretable absolute gap percentage).

Do not replace an invalid or missing target-session open with a later first-trade price unless the target definition is explicitly revised and separately versioned.

### 5.4 Target validity checks

At minimum, require:

- Finite, positive prices.
- `high >= low`.
- `high >= open` and `high >= close` where provider semantics make these checks applicable.
- `low <= open` and `low <= close` where applicable.
- Valid preceding regular session for the overnight gap.
- Consistent split adjustment across relevant prices.
- No unresolved duplicate or conflicting daily bars.
- No unexplained session mismatch.

Flag halts, suspensions, zero-volume sessions, abnormal provider corrections, and corporate actions. Do not automatically delete unusual market observations merely because they are extreme. Exclusion rules must be explicit, logged, and separately reported.

## 6. Event labels and threshold policy

Construct two independent binary labels:

- `y_range_event`: whether target-session range exceeds the trailing range threshold known at forecast origin.
- `y_gap_event`: whether target-session absolute gap exceeds the trailing gap threshold known at forecast origin.

### 6.1 Primary threshold definition

The PRD's initial policy is a per-security trailing 90th percentile over the preceding 252 valid observations.

For forecast origin `t` and target session `t+1`:

\[
Q^{R}_{i,t} = P_{90}(R_{i,t-251},\ldots,R_{i,t})
\]

\[
y^{R}_{i,t+1}=\mathbb{1}(R_{i,t+1}>Q^{R}_{i,t})
\]

For gap risk:

\[
Q^{G}_{i,t} = P_{90}(G_{i,t-251},\ldots,G_{i,t})
\]

\[
y^{G}_{i,t+1}=\mathbb{1}(G_{i,t+1}>Q^{G}_{i,t})
\]

Use only the 252 valid observations ending at and including the forecast-origin session. The target session must never contribute to its own threshold. Use strict `>` comparison. Specify and freeze the quantile interpolation method in configuration; default to a documented linear method unless the approved research protocol says otherwise.

### 6.2 Insufficient history

Do not generate an event label if the full required 252-observation history is unavailable, unless a separately approved alternative is specified. Do not silently reduce the lookback. Store threshold value, number of observations, quantile method, window endpoints, and threshold-policy version for every label.

### 6.3 Sensitivity analysis

The 95th percentile or alternative lookback periods may be prepared as separate, versioned sensitivity datasets only if explicitly configured. They must not replace the primary 90th-percentile/252-session policy after final test results are inspected.

## 7. Market feature specification

Features for forecast origin `t` may use only market observations available by `forecast_cutoff_at`. Since the cutoff is after the regular session, the completed origin-session OHLCV bar may be used only if Phase 2 verifies its availability by that cutoff.

All rolling windows are measured in valid exchange sessions, not calendar days. The initial candidate windows are 1, 5, 20, 60, and 252 sessions. Do not silently substitute shorter windows when history is missing; use explicit nulls and feature-validity flags.

### 7.1 Price and return features

For split-adjusted close `C_t`:

- `close_return_1 = ln(C_t / C_{t-1})`.
- `close_return_k = ln(C_t / C_{t-k})` for configured `k` in `{5,20,60}`.
- `intraday_return = ln(C_t / O_t)`.
- `signed_overnight_gap = ln(O_t / C_{t-1})`.
- `abs_overnight_gap = abs(signed_overnight_gap)`.
- `intraday_log_range = ln(H_t / L_t)`.

Store feature values and explicit availability metadata. Avoid using a vendor's dividend-adjusted close in formulas with raw OHLC.

### 7.2 Rolling range and gap features

For range and gap series through `t`, candidate features include rolling mean, median, standard deviation, maximum, and selected quantiles over configured windows `{5,20,60,252}`. Feature names must encode statistic and window, such as `range_log_mean_20` and `gap_abs_log_p90_60`.

All windows must end at `t`; no centered windows, backward-looking interpolation from future observations, or full-dataset statistics are allowed.

### 7.3 Volume features

Candidate features:

- `log_volume` where valid and positive.
- `volume_change_1`.
- Rolling mean and standard deviation of log volume.
- Volume ratio to trailing average.
- Rolling volume z-score.

Define zero-volume and missing-volume behavior explicitly. Do not convert missing volume to zero without a source-specific justification.

### 7.4 Benchmark and sector context

If Phase 1/2 approved a benchmark and point-in-time security/sector mapping, add same-origin-session benchmark and sector features. Align only to observations available by the forecast cutoff. Do not use current sector classifications as historical classifications without documenting the limitation.

If a valid historical mapping is unavailable, omit these features from the primary dataset and report the omission rather than inventing a mapping.

## 8. News feature specification and availability policy

News is a central research input. Construct separate news feature views with explicit source and timestamp-quality lineage.

### 8.1 Required article metadata

Preserve, where available:

- `article_id` and source-native ID.
- `publisher`.
- `headline` and text/summary reference.
- Ticker/security mappings and mapping confidence.
- `provider_published_at`.
- `first_observed_at` or vendor crawl/ingestion time.
- Our `ingested_at`.
- Original timezone/date semantics.
- Duplicate/near-duplicate group ID.
- Timestamp-quality class.
- Source dataset and source snapshot.

Never overwrite the original source timestamp when normalizing to UTC.

### 8.2 News availability classes

Use the Phase 1 approved classifications. At minimum, distinguish:

1. **Verified observed-time:** A trustworthy historical source-observed/first-seen timestamp exists.
2. **Verified publication-time:** A trustworthy, precise publication timestamp exists, but source-observed time is unavailable. Keep this distinct from observed-time data.
3. **Date-only lagged:** Only a date exists, and the date's timezone/calendar semantics are validated.
4. **Unverified/research-only:** Timestamp semantics or provenance cannot be established.

Do not combine these classes into one undifferentiated news feature set.

### 8.3 Eligibility at the cutoff

For precise timestamp classes, the source's validated availability timestamp must be `<= forecast_cutoff_at`. If both publication and first-observed timestamps are available and reliable, preserve both and define eligibility using the later relevant availability evidence. Do not treat a timestamp produced by a present-day download as historical first-observed time.

For publication-time-only records, label the experiment as publication-time proxy rather than actual vendor-observed availability. Keep results separately identifiable.

For FNSPID date-only records, use only the conservative lag policy approved in Phase 1. If the original date's timezone or meaning is unresolved, the record is ineligible for predictive features. Where semantics are validated, the default conservative policy is to make an article eligible no earlier than the 8 PM ET forecast cutoff following at least one complete subsequent US regular trading session after its recorded publication date. Implement this using the exchange calendar and source-date semantics, not a hard-coded one-calendar-day shift. Record the effective eligibility session and policy version.

Unverified records may be used for descriptive dataset analysis but not for primary predictive features.

### 8.4 News aggregation windows

For each forecast sample, aggregate eligible articles over trailing session-aware windows, initially 1, 5, and 20 completed US sessions. Use availability time, not an assumed date ordering, for precise timestamp classes. FNSPID date-only data must follow its separate lag policy.

Candidate aggregate features:

- Article count.
- Unique event/duplicate-group count.
- Unique publisher count.
- Positive, neutral, and negative sentiment counts/shares.
- Mean and dispersion of sentiment scores.
- News activity relative to trailing history.
- Recency summary.
- Aggregated text embeddings, only if model, tokenizer, pooling, truncation, and version are pinned.

Define treatment of empty news windows explicitly. Distinguish true zero eligible articles from missing provider coverage or a failed news-ingestion interval. Do not encode missing provider data as neutral sentiment.

### 8.5 Deduplication and entity matching

Use Phase 2 stable article IDs where available. Add deterministic exact and near-duplicate grouping with recorded method/version. Do not silently delete syndicated articles; preserve raw records and create a documented canonical event/article view.

Ticker/company associations must use effective-dated mappings where possible. Record mapping confidence and ambiguous cases. Do not distribute an article equally across all mentioned tickers without a defensible entity-relevance rule.

### 8.6 NLP versioning

If FinBERT or another NLP model is used, pin:

- Model repository and exact revision/commit.
- Tokenizer revision.
- Model and library versions.
- Text field used.
- Maximum token length and truncation rule.
- Batch/inference configuration.
- Output-label interpretation.
- Aggregation method.

Cache article-level outputs using a key derived from article content hash and NLP configuration. Never recompute silently under a new model version and overwrite prior features.

## 9. Dataset views and comparison design

Build the following logically separate dataset views for each target family:

| View | Features | Purpose |
|---|---|---|
| `market_only` | Market features | Primary market baseline input |
| `news_only` | Eligible news features | News-only comparison |
| `market_news` | Market + eligible news | Incremental news-value comparison |

Within news views, maintain separately versioned variants where relevant:

- `verified_observed_time`.
- `verified_publication_time_proxy`.
- `fnspid_date_lagged`.

Do not combine these variants into one primary result. Maintain comparable sample IDs and an intersection sample so market-only and combined comparisons can be conducted on identical forecast origins. Also preserve the broader market-only sample to quantify the cost of news coverage/missingness.

Construct target families:

- `range_continuous`.
- `gap_continuous`.
- `range_event`.
- `gap_event`.

## 10. Missing data and eligibility policy

Every feature and sample must distinguish:

- Observed value.
- Structurally unavailable value.
- Source coverage missing.
- Ingestion failure.
- Not applicable.
- Excluded by policy.

Do not forward-fill OHLC prices across missing sessions. Do not silently impute market targets. Feature imputation, scaling, and other learned preprocessing belong inside model-training pipelines in later phases and must be fit only on training data.

A sample-level eligibility report must state why each excluded sample was excluded. Keep extreme but valid market observations unless an explicit data-integrity rule proves the record invalid.

## 11. Chronological split manifest

Phase 3 must support deterministic chronological partition assignment, but must not invent date boundaries.

Read approved boundaries from the experiment protocol/configuration. If boundaries have not been approved, generate a template marked `UNFROZEN` and do not claim a finalized train/validation/calibration/test split.

Rules:

- Partition by `target_session` or an explicitly approved equivalent, consistently.
- All securities for a given target session must belong to the same partition.
- Preserve forecast origin and target dates.
- Keep the final test interval untouched by model/feature selection.
- Record split boundary dates and configuration hashes.
- Ensure training target sessions precede validation target sessions, and so on.
- If later evaluation uses overlapping multi-session labels, implement a purge/embargo policy appropriate to the label horizon. Current primary targets have a one-session horizon; do not invent a larger embargo without justification.

No scaling, imputation, feature selection, or learned transformation may be fit using validation, calibration, or test observations during Phase 3.

## 12. Required output structure

Adapt to the existing Phase 2 repository conventions rather than replacing them. A suggested logical structure is:

```text
 data/
   raw/                         # immutable source snapshots
   staging/                     # normalized intermediate records
   curated/                     # validated canonical tables
   processed/
     labels/
     features/
       market/
       news/
     datasets/
       range_continuous/
       gap_continuous/
       range_event/
       gap_event/
   reports/
     phase_3/

 configs/
   dataset_build/
   targets/
   features/
   news_availability/
   splits/

 src/marketpulse/
   datasets/
   labels/
   features/
   news/
   calendar/
   validation/
   lineage/

 tests/
   unit/
   integration/
   leakage/
   fixtures/

docs/
   PHASE_3_DATASET_CONSTRUCTION_SPECIFICATION.md
   PHASE_3_DATA_DICTIONARY.md
   PHASE_3_DATASET_CARD.md
   PHASE_3_LEAKAGE_AUDIT.md
   PHASE_3_GATE_DECISION.md
```

Use Parquet or the established Phase 2 storage format. Preserve partition metadata and avoid a large number of tiny files. Use deterministic naming and versioned manifests.

## 13. Required CLI capabilities

Implement commands consistent with the existing application conventions. At minimum, support equivalent operations to:

- Inspect available Phase 2 source snapshots.
- Build target labels.
- Build market features.
- Build news features by availability class.
- Build each dataset view.
- Generate the split manifest/template.
- Run data-quality checks.
- Run point-in-time/leakage tests.
- Rebuild a dataset from a fixed manifest/configuration.

Commands must support dry-run/preview where appropriate, structured logs, non-zero exit codes on hard failures, and safe handling of credentials. Never print API keys or secrets.

## 14. Automated tests and leakage controls

Implement tests for at least the following conditions:

### 14.1 Time and session tests

- Forecast cutoff uses `America/New_York` and converts correctly across daylight-saving transitions.
- Next target session comes from the exchange calendar, including holidays and early closes.
- Target session is strictly after forecast origin.
- No future session bar enters forecast-origin market features.
- All feature availability timestamps are `<= forecast_cutoff_at` for strict eligible datasets.
- A date-only news article cannot enter before its approved conservative eligibility session.

### 14.2 Label tests

- Range label matches an independently calculated `ln(high/low)`.
- Gap label matches an independently calculated `abs(ln(open/previous_close))`.
- Signed gap is preserved separately.
- Split adjustment is consistent across adjacent close/open prices.
- Target-session observation is excluded from its own rolling event threshold.
- Threshold uses exactly the configured preceding valid observations and quantile method.
- Insufficient history yields a missing/ineligible event label, not a fallback threshold.

### 14.3 Data-integrity tests

- Duplicate source bars are detected and resolved only under documented precedence.
- Conflicting bars are quarantined or reported, not silently selected.
- Invalid OHLC values are rejected or quarantined.
- Missing sessions are reported.
- No forward filling of targets occurs.
- Corporate-action anomalies are flagged.
- Ticker/security mappings are effective-date aware.

### 14.4 News tests

- Publication, observed, ingestion, and cutoff timestamps are preserved separately.
- Present-day ingestion time is never substituted for historical first-observed time.
- Unverified timestamp classes cannot enter primary news features.
- Duplicate grouping is deterministic and source records remain traceable.
- Missing news coverage is distinguishable from zero eligible articles.
- Text-model and feature versions are pinned in output manifests.

### 14.5 Split tests

- All securities for a target session remain in one partition.
- Split assignment is deterministic.
- No target session appears in multiple partitions.
- Boundaries marked `UNFROZEN` cannot be reported as finalized.

### 14.6 Adversarial leakage tests

Create synthetic fixtures where a deliberately future-dated article or future market bar is added. The pipeline must exclude it or fail the relevant test. Add fixtures around DST changes, holidays, early closes, ticker changes, splits, and missing sessions.

## 15. Required deliverables

Phase 3 is not complete until all applicable outputs exist:

1. Versioned target-generation code and configuration.
2. Versioned market-feature code and dictionary.
3. Versioned news-feature code and availability policy.
4. Four target datasets or clearly documented blocked targets.
5. Market-only, news-only, and combined dataset views where source eligibility permits.
6. Common-sample manifest for fair market-only versus multimodal comparison.
7. Sample eligibility and exclusion report.
8. Label distribution and threshold report.
9. Feature missingness report.
10. News coverage and timestamp-class report by date/ticker/source.
11. Data lineage and reproducibility manifests.
12. Chronological split manifest or explicitly `UNFROZEN` template.
13. Automated unit, integration, and leakage tests.
14. `PHASE_3_DATA_DICTIONARY.md`.
15. `PHASE_3_DATASET_CARD.md`.
16. `PHASE_3_LEAKAGE_AUDIT.md`.
17. `PHASE_3_GATE_DECISION.md`.

## 16. Acceptance criteria

A requirement passes only with evidence. A script existing is not proof that it works.

| Gate | Acceptance condition |
|---|---|
| P3-01 Sources | Only Phase 1/2-approved source snapshots are used |
| P3-02 Targets | Range and gap formulas match independent test calculations |
| P3-03 Events | Thresholds use only prior 252 valid observations and are versioned |
| P3-04 Market features | Feature windows are backward-looking and reproducible |
| P3-05 News eligibility | Each news view uses its explicit timestamp class and policy |
| P3-06 Leakage | All required point-in-time and adversarial tests pass |
| P3-07 Missingness | Zero, missing, unavailable, and failed coverage are distinguishable |
| P3-08 Comparability | Common sample IDs exist for fair market-only/combined comparison where possible |
| P3-09 Reproducibility | Same source snapshot + config yields identical logical data and manifest hashes |
| P3-10 Documentation | Dataset card, dictionary, lineage, audit, and gate decision are complete |
| P3-11 Splits | Approved split config is applied, or split remains explicitly unfrozen |

Do not impose arbitrary target coverage percentages or claim a model-performance threshold in this phase. Report actual coverage and its implications.

## 17. Gate decision

The final Phase 3 decision must be one of:

- **GO:** Required datasets are built, core checks pass, provenance is traceable, and no critical leakage issue remains.
- **CONDITIONAL GO:** Core datasets are usable, but clearly bounded non-critical source or coverage limitations remain. State exactly which dataset views are permitted.
- **NO-GO:** Target construction, source provenance, point-in-time correctness, or reproducibility has a critical unresolved failure.

A GO for market-only datasets does not automatically mean GO for news-enhanced datasets. Report separate decisions for:

- Market-only range/gap datasets.
- Verified-time news datasets.
- Publication-time-proxy datasets.
- FNSPID date-lagged datasets.

## 18. Final report format

`PHASE_3_GATE_DECISION.md` must include:

1. Executive decision and date.
2. Phase 1/2 prerequisite evidence reviewed.
3. Source snapshot IDs and hashes.
4. Dataset versions and row counts.
5. Date coverage by ticker/source.
6. Label distribution and event frequencies.
7. Feature counts and missingness.
8. News timestamp-class counts and coverage.
9. Excluded sample counts and reasons.
10. Leakage test results, including adversarial tests.
11. Rebuild/reproducibility test results.
12. Known limitations and unresolved decisions.
13. Separate gate decisions for each dataset view.
14. Exact next-phase prerequisites.

Do not train models in this phase. Stop after the Phase 3 gate decision and report what is ready for Phase 4.
