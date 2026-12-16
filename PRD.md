
# MarketPulse

# Product Requirements Document (PRD) v2.0

**Document Type:** Product Requirements and Technical Product Specification
**Version:** 2.0
**Status:** Approved Design Direction, Pending Technical Validation
**Project:** MarketPulse
**Category:** Financial Technology / Applied Machine Learning
**Market:** United States Equities
**Forecast Horizon:** Next Trading Session
**Primary Product:** Multimodal Market-Risk Dashboard
**Primary Research Focus:** Incremental Predictive Value of Financial News
**Secondary Research Focus:** Forecast Reliability Under Distribution Shift

---

# 1. Executive Summary

## 1.1 Product Overview

MarketPulse is a multimodal machine learning platform designed to estimate next-session market risk across US equities.

The platform integrates historical stock market information and financial news to generate two distinct risk forecasts:

1. **Intraday Range Risk:** The expected magnitude of the next trading session's high-low price range.
2. **Overnight Gap Risk:** The expected magnitude of the price difference between the previous session's closing price and the next session's opening price.

These risks are modeled separately because they represent different market phenomena and may respond differently to financial information.

MarketPulse will investigate whether financial news contributes incremental predictive information beyond conventional market-only forecasting models.

The platform will also evaluate whether its forecasts remain reliable when market conditions change.

The final product will combine:

- Multimodal financial data ingestion.
- Point-in-time data processing.
- Statistical forecasting.
- Machine learning.
- Financial natural language processing.
- Probability estimation.
- Forecast uncertainty.
- Reliability monitoring.
- Interactive market-risk visualization.

## 1.2 Product Vision

Build a comprehensive market-risk intelligence platform that transforms historical market information and financial news into transparent, uncertainty-aware forecasts of upcoming equity price-range and overnight-gap risks.

## 1.3 Product Positioning

MarketPulse is a **market-risk forecasting and analytical platform**, not a stock-direction prediction system.

Its outputs describe the magnitude and probability of potential market movements.

It does not issue buy or sell instructions, execute trades, or guarantee investment outcomes.

## 1.4 Core Differentiation

The defining research question is:

**Does financial news provide incremental predictive information for next-session intraday range risk and overnight gap risk beyond historical market data, and how reliable are the resulting forecasts?**

This question determines the modeling strategy, experimental design, and product architecture.

---

# 2. Product Objectives

## 2.1 Primary Objectives

### O1. Forecast Intraday Range Risk

Estimate the magnitude of the next trading session's high-low price range.

### O2. Forecast Overnight Gap Risk

Estimate the magnitude of the overnight price gap between the previous closing price and the next opening price.

### O3. Integrate Financial News

Investigate whether point-in-time financial news features improve forecasts compared with market-only models.

### O4. Evaluate Predictive Reliability

Evaluate probability calibration, prediction intervals, uncertainty, and forecasting performance.

### O5. Investigate Distribution Shift

Determine whether forecasting performance deteriorates under changing market conditions.

### O6. Deliver a Complete Application

Develop and deploy an interactive multimodal market-risk dashboard backed by reproducible forecasting pipelines.

## 2.2 Secondary Objectives

- Compare statistical and machine learning forecasting approaches.
- Investigate the usefulness of financial sentiment and contextual text representations.
- Provide interpretable model diagnostics.
- Maintain reproducible historical experiments.
- Develop an architecture capable of supporting additional equities.

## 2.3 Non-Objectives

MarketPulse will not:

- Predict future stock direction as its principal objective.
- Generate trading recommendations.
- Automatically execute transactions.
- Claim guaranteed prediction accuracy.
- Claim news sentiment establishes causation.
- Provide high-frequency trading signals.
- Present unvalidated predictions as reliable financial advice.

---

# 3. Target Users and User Requirements

## 3.1 Primary Users

MarketPulse targets users interested in quantitative market analysis and financial risk intelligence.

| User                          | Primary Requirement                                     |
| ----------------------------- | ------------------------------------------------------- |
| Market researchers            | Examine upcoming price-range and gap risk               |
| Quantitative finance learners | Understand statistical and ML risk forecasts            |
| Data scientists               | Compare multimodal forecasting approaches               |
| Financial ML researchers      | Investigate news information and predictive reliability |

## 3.2 Core User Stories

**US-001: Equity Risk Overview**

As a user, I want to select a US equity and view its predicted next-session range and gap risks separately.

**US-002: News Intelligence**

As a user, I want to examine financial news that was available to the prediction system and understand its contribution to the forecast.

**US-003: Forecast Comparison**

As a user, I want to compare different model forecasts and inspect their historical performance.

**US-004: Reliability Monitoring**

As a user, I want to know whether the model's predictions have remained reliable across different market conditions.

**US-005: Historical Analysis**

As a user, I want to inspect historical forecasts alongside actual outcomes.

**US-006: Watchlist Monitoring**

As a user, I want to monitor several selected securities through one dashboard.

---

# 4. Forecasting Target Definitions

This section establishes the mathematical foundation of MarketPulse.

The system must not use the terms realized volatility and high-low range interchangeably.

The initial project uses daily OHLC data. Therefore, it forecasts two observable price-movement measurements rather than claiming to calculate true intraday realized variance.

## 4.1 Target A: Intraday Range Magnitude

**Target identifier:** `intraday_range_next_session`

The target measures the price range within the next regular trading session.

Definition:

\[
R_t=\ln\left(\frac{H_t}{L_t}\right)
\]

Where:

- \(H_t\): Highest price during session \(t\).
- \(L_t\): Lowest price during session \(t\).
- \(R_t\): Log high-low range.

The forecast made after session \(t\) closes is:

\[
\hat R_{t+1|t}
\]

The dashboard may convert the predicted log range into a percentage high-low range:

\[
\text
=====

100\left(e^{\hat R_{t+1|t}}-1\right)
\]

This target measures intraday high-low range magnitude.

It does not capture the complete intraday price path and is not equivalent to conventional realized volatility.

## 4.2 Target B: Overnight Gap Magnitude

**Target identifier:** `overnight_gap_next_session`

This target measures the absolute price gap between the previous closing price and the next session's opening price.

Definition:

\[
G_t=
\left|
\ln\left(\frac{O_t}{C_{t-1}}\right)
\right|
\]

Where:

- \(O_t\): Opening price of session \(t\).
- \(C_{t-1}\): Closing price of the previous trading session.
- \(G_t\): Absolute overnight gap.

The forecast is:

\[
\hat G_{t+1|t}
\]

The dashboard may convert the forecast into a percentage:

\[
\text
=====

100\left(e^{\hat G_{t+1|t}}-1\right)
\]

The signed overnight return will also be retained for historical analysis:

\[
g_t=\ln\left(\frac{O_t}{C_{t-1}}\right)
\]

However, predicting the direction of the gap is not a primary objective.

## 4.3 Target Separation

The targets must remain independent throughout data processing, training, evaluation, and product presentation.

| Property           | Intraday Range             | Overnight Gap               |
| ------------------ | -------------------------- | --------------------------- |
| Measurement        | High-low ratio             | Previous close to next open |
| Required fields    | High, low                  | Previous close, next open   |
| Primary risk       | Within-session price range | Overnight repricing         |
| Prediction horizon | Next session               | Next session                |
| Evaluation         | Separate                   | Separate                    |
| Dashboard          | Separate forecast card     | Separate forecast card      |

The two targets must not be combined into one generalized volatility metric.

## 4.4 Event Classification Targets

In addition to continuous forecasts, the system will estimate the probability of unusual movements.

Two independent classification targets will be created:

- `range_event_next_session`
- `gap_event_next_session`

An event occurs when the relevant measurement exceeds its own historical threshold.

Proposed primary threshold:

The rolling 90th percentile of the security's previous 252 valid trading-session observations.

For example:

\[
Q^_
===

P_{90}(R_{i,t-251},...,R_{i,t})
\]

Then:

\[
Y^_
===

\mathbb{1}
\left(R_{i,t+1}>Q^{R}_{i,t+1}\right)
\]

The overnight gap event follows the equivalent formulation using \(G\).

Important constraints:

- The threshold must use historical observations available at the forecast cutoff.
- Thresholds must be calculated separately for each security.
- The threshold definition must be frozen before final test evaluation.
- A security without sufficient historical observations must not receive an unsupported event classification.
- A 95th-percentile threshold may be evaluated as a sensitivity analysis, not substituted opportunistically after viewing test results.

This design allows MarketPulse to examine continuous magnitude forecasting and unusual-event probability estimation independently.

---

# 5. Forecast Timing and Information Availability

## 5.1 Primary Forecasting Schedule

The primary model generates forecasts after the regular US equity trading session.

Proposed operational cutoff:

**8:00 PM Eastern Time on each eligible trading session.**

This allows the system to process the finalized regular-session market data and eligible after-hours news.

The exact forecast freeze must be recorded for every prediction.

The forecast will estimate:

- Next-session intraday range.
- Next-session overnight gap.
- Probability of an unusual range event.
- Probability of an unusual gap event.

## 5.2 Data Availability Rules

Each input must have an associated availability timestamp or explicitly documented date-level availability.

The system must distinguish:

1. Original publication timestamp.
2. First-observed timestamp, where available.
3. Data retrieval timestamp.
4. Prediction cutoff timestamp.

For strict point-in-time features, the publication or first-observed timestamp must be demonstrably earlier than the forecast cutoff.

## 5.3 Extended-Hours Information

The primary forecast excludes information published after the 8:00 PM ET cutoff.

This means that information emerging later overnight or before the next market open cannot influence the original forecast.

This limitation must be visible in documentation.

A subsequent pre-market forecast refresh may be introduced as a separate product capability, with its own forecast timestamp and evaluation protocol.

It must not be retrospectively mixed with the primary after-close forecasting experiment.

## 5.4 Trading Calendar

The system must account for:

- US exchange holidays.
- Early-close sessions.
- Daylight saving transitions.
- Weekend closures.
- Missing trading sessions.
- Corporate-action events.

Session identification must use a validated US exchange calendar rather than assuming every weekday is a trading day.

---

# 6. Data Strategy

## 6.1 Data Sources

MarketPulse will use two categories of data.

### A. Historical Research Data

FNSPID is a mandatory component of the historical research pipeline.

Its purpose is to support:

- Historical multimodal experiments.
- Financial news feature engineering.
- Market-only versus news-enhanced model comparisons.
- Dataset quality audits.
- Historical forecasting evaluation.

The dataset must be retained as a distinct, identifiable source.

### B. Current Operational Data

A separate current-data provider must be evaluated for the deployed dashboard.

It must supply:

- Current US equity OHLCV observations.
- Current financial news.
- Publication timestamps.
- Ticker or company associations.
- Historical data access sufficient for model initialization and validation.

FNSPID alone cannot power a genuinely current dashboard because its published historical dataset ends in 2023.

The operational provider must be selected after feasibility, timestamp, coverage, cost, and licensing assessments.

## 6.2 Mandatory FNSPID Workstream

FNSPID must be ingested and audited even when its limitations prevent some records from being used in strict point-in-time experiments.

The system will maintain three data classifications.

**Classification A: Verified Point-in-Time**

News records with independently supportable publication timestamps and a valid time relationship to the forecast cutoff.

Eligible for strict point-in-time experiments and, where current and licensed, forecasting.

**Classification B: Date-Level / Lagged Research**

News records with date-level information but no verified publication time.

These records can enter a separate conservative historical experiment only after the date convention, timezone interpretation, and lagging policy have been documented.

They must never be described as precisely timestamped.

**Classification C: Research-Only / Unverified**

Records with unresolved timestamp, provenance, or alignment concerns.

These remain accessible for dataset auditing and descriptive analysis but are excluded from primary predictive claims.

No record may move between classifications without a documented validation decision.

## 6.3 FNSPID Audit Requirements

The audit must investigate:

- Raw timestamp format.
- Date-only versus time-specific observations.
- Timezone consistency.
- Missing timestamps.
- Duplicate records.
- Near-duplicate articles.
- Publisher coverage.
- Ticker mapping quality.
- Missing article text.
- Timestamp anomalies.
- Date alignment with market sessions.
- Historical OHLC data quality.
- Corporate-action treatment.

The audit report must include counts and percentages for every classification.

A comparison of original dataset documentation against observed raw files is mandatory.

The project must preserve the original raw data fields and never silently overwrite timestamps during normalization.

## 6.4 Market Data Requirements

Required fields:

| Field                       | Description                       |
| --------------------------- | --------------------------------- |
| `ticker`                  | Security identifier               |
| `session_date`            | Exchange trading date             |
| `open`                    | Session opening price             |
| `high`                    | Session high                      |
| `low`                     | Session low                       |
| `close`                   | Session closing price             |
| `volume`                  | Trading volume                    |
| `source_timestamp`        | Provider's data timestamp         |
| `ingestion_timestamp`     | Retrieval time                    |
| `corporate_action_factor` | Applicable adjustment information |

The project must establish a consistent price adjustment policy.

Stock splits, dividends, mergers, ticker changes, and delistings must be investigated to avoid artificial range or gap observations.

Raw and adjusted fields should be retained separately wherever available.

## 6.5 News Data Requirements

Required fields:

| Field                     | Description                               |
| ------------------------- | ----------------------------------------- |
| `article_id`            | Unique record identifier                  |
| `headline`              | Article headline                          |
| `article_text`          | Available text                            |
| `publisher`             | News publisher                            |
| `ticker`                | Associated security                       |
| `publication_timestamp` | Recorded publication time                 |
| `first_seen_timestamp`  | First observed availability, if available |
| `retrieval_timestamp`   | Ingestion time                            |
| `source_url`            | Original source                           |
| `timestamp_quality`     | Validation classification                 |
| `duplicate_group_id`    | Duplicate or event grouping               |

## 6.6 Universe Selection

The system will support user-selected equities for dashboard monitoring.

However, historical model evaluation must use a separately documented research universe.

The research universe must account for:

- Historical security eligibility.
- Liquidity criteria.
- Historical index membership, where applicable.
- Delisted securities.
- Ticker changes.
- Corporate actions.
- Sufficient historical coverage.

Using today's surviving index constituents as the sole historical universe is not acceptable without a documented survivorship-bias limitation.

The initial universe and all inclusion rules must be frozen before final evaluation.

---

# 7. Feature Engineering

## 7.1 Market Features

The market feature pipeline should generate:

### Price Features

- Historical close-to-close returns.
- Absolute returns.
- High-low range.
- Overnight gap magnitude.
- Signed overnight return.
- Open-to-close returns.
- Lagged range.
- Lagged overnight gap.

### Rolling Statistical Features

- 5-session statistics.
- 20-session statistics.
- 60-session statistics.
- 252-session statistics, where sufficient history exists.

Candidate measures include:

- Mean.
- Median.
- Standard deviation.
- Maximum.
- Percentiles.
- Exponentially weighted averages.

### Volume Features

- Volume changes.
- Rolling average volume.
- Abnormal volume relative to historical observations.
- Volume-to-average-volume ratios.

### Market Context Features

- Broad-market benchmark returns.
- Broad-market range and gap measures.
- Sector-level market behavior.
- Cross-sectional market dispersion.

All features must be calculated using information available by the relevant cutoff.

## 7.2 Financial News Features

The financial news pipeline must initially investigate three feature groups.

### A. News Activity

- Total news count.
- Unique article count.
- Publisher count.
- News frequency over recent windows.
- News activity relative to historical frequency.

### B. Sentiment

Use FinBERT or an equivalent financial-language model to extract:

- Positive sentiment.
- Negative sentiment.
- Neutral sentiment.
- Aggregate sentiment.
- Sentiment dispersion.

Sentiment aggregation must account for duplicate articles and unequal news volume.

### C. Text Representations

Investigate:

- Headline embeddings.
- Article embeddings, where permitted.
- Aggregated ticker-specific embeddings.
- News similarity and clustering.

Complex text representations should be introduced only after simpler news features are established.

## 7.3 News Deduplication and Relevance

The system must identify:

- Exact duplicates.
- Near-duplicate articles.
- Repeated syndication.
- Articles associated with several companies.
- Articles with weak ticker relevance.

One underlying event should not automatically be interpreted as multiple independent information events.

## 7.4 Feature Governance

Each feature must have:

- A unique identifier.
- A mathematical definition.
- A lookback window.
- An availability rule.
- A missing-value policy.
- A normalization policy.
- An economic interpretation.

Feature definitions must be version-controlled.

---

# 8. Model Development

## 8.1 Modeling Structure

MarketPulse will maintain independent prediction pipelines for:

1. Intraday range magnitude.
2. Overnight gap magnitude.
3. Unusual intraday range events.
4. Unusual overnight gap events.

The system may share common data and feature infrastructure, but target-specific model behavior and evaluation must remain distinguishable.

## 8.2 Baseline Models

Each prediction task must first be evaluated against simple statistical models.

| Baseline                           | Purpose                           |
| ---------------------------------- | --------------------------------- |
| Last-observation baseline          | Persistence comparison            |
| Rolling mean                       | Basic historical reference        |
| Rolling median                     | Robust reference                  |
| EWMA                               | Recency-weighted reference        |
| HAR-style multi-horizon regression | Multi-scale historical dependence |
| Logistic regression                | Event-probability baseline        |

GARCH models may be included as additional statistical references where the corresponding return-series formulation is appropriate.

The project must not label a model as superior merely because it beats a weak naive baseline.

## 8.3 Machine Learning Models

Initial ML candidates:

- Random Forest.
- XGBoost.
- LightGBM.
- Regularized linear models.

The initial preference is for strong tabular models rather than immediately introducing complex deep-learning architectures.

PyTorch and transformer-based architectures can support advanced experiments if sufficient data and a demonstrable research need exist.

## 8.4 Multimodal Model Configurations

Three mandatory model configurations will be compared.

**Model A: Market-Only**

Inputs:

Historical price data, volume, range, overnight gap, and market context.

**Model B: News-Only**

Inputs:

News activity, sentiment, and eligible text representations.

**Model C: Market + News**

Inputs:

Market features combined with valid financial news features.

All three configurations must use consistent prediction dates and comparable eligible samples.

The comparison between Market-Only and Market + News is the primary test of incremental news value.

## 8.5 Output Distribution

The model should move beyond a single point estimate.

For each continuous forecasting task, investigate:

- Conditional median forecast (P50).
- Upper-tail forecast (P90).
- Prediction interval or additional conditional quantiles, where supported.

For each unusual-event task, generate:

- Probability of an unusual intraday range event.
- Probability of an unusual overnight gap event.

The probability outputs must be calibrated using data separate from model fitting.

---

# 9. Research Hypotheses

## 9.1 Primary Research Question

Does point-in-time financial news provide incremental predictive information for next-session intraday range and overnight gap forecasting beyond market-only models?

## 9.2 Hypotheses

**H1: Intraday Range**

Market + News models may outperform Market-Only models in forecasting next-session intraday range magnitude.

**H2: Overnight Gap**

Market + News models may outperform Market-Only models in forecasting next-session overnight gap magnitude.

**H3: Target-Specific News Value**

The predictive contribution of news may differ between intraday range and overnight gap risk.

**H4: Forecast Reliability**

Probability calibration may deteriorate when the distribution of market conditions changes.

**H5: Reliability Improvement**

A carefully validated calibration or adaptive procedure may improve predictive reliability relative to an unadjusted forecasting approach.

These are testable hypotheses, not promised outcomes.

## 9.3 Negative Results

A failure to outperform statistical or market-only baselines is an acceptable research finding.

The project must investigate:

- Data quality.
- Timestamp availability.
- Feature relevance.
- Information redundancy.
- Class imbalance.
- Market regime.
- Forecasting horizon.
- Model complexity.

The project must not repeatedly modify experiments until a favorable result appears.

---

# 10. Experimental Evaluation

## 10.1 Chronological Evaluation

Random train-test splitting is prohibited for the primary forecasting experiments.

The project must implement chronological evaluation.

Proposed structure:

1. Training period.
2. Validation period.
3. Calibration period.
4. Final untouched test period.

Walk-forward evaluation should supplement the main chronological holdout.

All securities observed on the same trading date must remain in the same chronological partition.

This reduces cross-sectional contamination from shared market events.

## 10.2 Continuous Forecast Metrics

For range and gap forecasts:

- Mean Absolute Error (MAE).
- Root Mean Squared Error (RMSE).
- Quantile or pinball loss.
- Relative improvement over baselines.

Metrics must be reported separately for the two forecasting targets.

MAPE should not be used as a primary metric without establishing that its denominator behavior is appropriate.

## 10.3 Event Probability Metrics

For both event classifiers:

- Brier Score.
- Log Loss.
- Precision.
- Recall.
- F1 Score.
- Precision-Recall AUC.

Because unusual events may be relatively infrequent, accuracy alone is insufficient.

## 10.4 Calibration Metrics

Required analyses:

- Reliability diagrams.
- Brier Score.
- Calibration intercept.
- Calibration slope.
- Expected Calibration Error.
- Calibration by market regime.
- Calibration over rolling evaluation windows.

ECE must document binning choices and should not be treated as the sole calibration criterion.

Calibration must be fitted independently from final test observations.

## 10.5 Prediction Interval Evaluation

Where quantile forecasting is implemented, evaluate:

- Empirical interval coverage.
- Interval width.
- Quantile loss.
- Coverage across relevant market regimes.

Wide intervals must not be presented as automatically superior merely because they achieve higher coverage.

## 10.6 Distribution-Shift Analysis

The project must investigate:

- Changes in input-feature distributions.
- Changes in range and gap distributions.
- Forecasting-error deterioration.
- Calibration deterioration.
- Changes in event frequency.
- Differences across market regimes.

Potential methods:

- Rolling-window evaluation.
- Historical regime segmentation.
- Distribution-distance measurements.
- Change detection.
- Adaptive calibration experiments.

Conformal prediction and Adaptive Conformal Inference may be considered after a reliable baseline has been established.

Their assumptions and limitations under temporal dependence must be documented.

## 10.7 Statistical Comparison

Primary model comparisons should include suitable paired statistical evaluation.

The project should investigate:

- Paired forecast-loss comparisons.
- Block-bootstrap confidence intervals.
- Appropriate multiple-comparison controls.
- Sensitivity to evaluation periods.

The project should distinguish numerical improvement from statistically supported improvement.

---

# 11. Dashboard Requirements

The dashboard is the principal user-facing product.

## 11.1 Dashboard Overview

The overview page should show:

- Selected equity.
- Latest eligible market-data timestamp.
- Next-session intraday range forecast.
- Next-session overnight gap forecast.
- Probability of unusual range.
- Probability of unusual gap.
- Forecast quantiles.
- Data freshness.
- Recent reliability information.

## 11.2 Equity Detail Page

### A. Risk Overview

Display separate forecast cards for:

- Intraday range magnitude.
- Overnight gap magnitude.
- Range-event probability.
- Gap-event probability.

### B. Historical Market Analysis

Display:

- Price history.
- Historical high-low range.
- Historical overnight gaps.
- Forecast versus actual outcomes.
- Historical event occurrences.

### C. Financial News

Display:

- Relevant headlines.
- Publisher.
- Publication timestamp.
- Associated ticker.
- Timestamp-quality status.
- News volume.
- Sentiment summary.

The user must be able to distinguish between news records used for the forecast and records displayed only for historical context.

### D. Model Reliability

Display:

- Recent forecasting errors.
- Historical calibration diagrams.
- Probability performance.
- Prediction interval performance.
- Regime-specific performance.
- Data-quality warnings.

The dashboard must not turn all these measures into an unsupported universal confidence score.

## 11.3 Watchlist

Users should be able to maintain a configurable watchlist.

The watchlist should display each selected security's two risk forecasts independently.

## 11.4 Historical Replay

The platform must support historical replay.

A user should be able to select a historical forecasting date and inspect:

- The information available at that time.
- The forecast generated.
- The actual subsequent outcome.
- The model version.
- The data and timestamp quality.

Historical replay must not accidentally display future information in its input panel.

## 11.5 Educational Transparency

Every prediction should identify:

- Forecast generation time.
- Target session.
- Model version.
- Data freshness.
- Forecasting configuration.
- Applicable data limitations.

The dashboard is an analytical and educational tool, not an investment recommendation service.

---

# 12. Technical Architecture

## 12.1 Architecture Overview

MarketPulse will use a modular architecture consisting of:

1. Data ingestion.
2. Data validation.
3. Data storage.
4. News processing.
5. Feature engineering.
6. Target generation.
7. Model training.
8. Model evaluation.
9. Prediction API.
10. Dashboard.
11. Monitoring.

## 12.2 Logical Data Flow

```text
        HISTORICAL DATA                 CURRENT DATA
        FNSPID                         Market Provider
           |                                |
           |                          News Provider
           |                                |
           +---------------+----------------+
                           |
                  DATA INGESTION
                           |
                   DATA VALIDATION
                           |
                 TIMESTAMP CLASSIFICATION
                           |
                HISTORICAL DATA STORAGE
                           |
                  FEATURE ENGINEERING
                           |
              TARGET-SPECIFIC DATASETS
                           |
             +-------------+-------------+
             |             |             |
          RANGE          GAP          NEWS
          MODELS        MODELS       FEATURES
             |             |             |
             +-------------+-------------+
                           |
                  MULTIMODAL FUSION
                           |
                CALIBRATION / UNCERTAINTY
                           |
                    MODEL REGISTRY
                           |
                    PREDICTION API
                           |
                    MARKETPULSE UI
                           |
                 MONITORING / LOGGING
```

## 12.3 Proposed Technology Stack

| Layer                | Technology                      |
| -------------------- | ------------------------------- |
| Programming          | Python                          |
| Data processing      | Pandas or Polars                |
| Numerical computing  | NumPy                           |
| Statistical modeling | Statsmodels, ARCH               |
| ML                   | Scikit-learn                    |
| Gradient boosting    | XGBoost / LightGBM              |
| NLP                  | Transformers / FinBERT          |
| Deep learning        | PyTorch, where required         |
| Storage              | Parquet, DuckDB, PostgreSQL     |
| Experiment tracking  | MLflow                          |
| Data validation      | Pandera                         |
| API                  | FastAPI                         |
| Dashboard            | Streamlit                       |
| Deployment           | Docker and cloud infrastructure |
| Version control      | Git and GitHub                  |

The technology stack may evolve as implementation requirements become clearer.

No dependency should be introduced without a defined technical purpose.

## 12.4 Model Registry

Every registered model must contain:

- Model identifier.
- Model version.
- Target definition.
- Training period.
- Feature configuration.
- Dataset version.
- Evaluation results.
- Calibration configuration.
- Known limitations.

## 12.5 Prediction API

The API should support:

- Retrieving latest forecasts.
- Retrieving forecasts by ticker and date.
- Retrieving historical outcomes.
- Retrieving reliability diagnostics.
- Health and data-freshness checks.

Example logical endpoints:

```text
GET /api/v1/forecast/{ticker}
GET /api/v1/forecast/{ticker}/history
GET /api/v1/risk/{ticker}
GET /api/v1/reliability/{ticker}
GET /api/v1/news/{ticker}
GET /api/v1/system/health
```

These endpoints describe the proposed interface, not a claim that they already exist.

---

# 13. Reliability, Security, and Quality Requirements

## 13.1 Data Reliability

The system must:

- Detect missing sessions.
- Detect duplicate observations.
- Identify invalid OHLC records.
- Verify timestamp consistency.
- Document ticker-mapping failures.
- Identify stale data.
- Retain raw source records.
- Maintain traceable transformations.

## 13.2 Forecast Reliability

The system must distinguish:

**Valid forecast:** All required input and model checks pass.

**Degraded forecast:** A forecast can be calculated, but relevant data-quality or reliability warnings exist.

**Unavailable forecast:** Required data or model conditions are not satisfied.

No invalid forecast should be silently displayed as a normal result.

## 13.3 Security

The system must:

- Protect API credentials.
- Avoid committing secrets to GitHub.
- Use environment-based configuration.
- Apply appropriate access controls.
- Avoid exposing restricted third-party content.
- Document data-retention requirements.

## 13.4 Reproducibility

Every experiment should record:

- Source dataset version.
- Dataset hash where practical.
- Target definition.
- Feature definitions.
- Training and testing dates.
- Model configuration.
- Random seeds.
- Software dependencies.
- Evaluation output.

## 13.5 Monitoring

Monitor:

- Data-ingestion failures.
- Stale records.
- Missing forecasts.
- Feature distribution changes.
- Forecast distribution changes.
- Prediction errors.
- Calibration changes.
- Model-version changes.

---

# 14. Full Product Deployment

The user-facing application is a core deliverable rather than an optional final enhancement.

However, deployment must distinguish between historical research and validated current forecasting.

## 14.1 Deployment Mode A: Historical Research

Uses:

- FNSPID historical observations.
- Audited historical news.
- Historical market records.
- Frozen model versions.

Capabilities:

- Historical forecast replay.
- Model comparisons.
- News analysis.
- Reliability evaluation.
- Forecast visualization.

## 14.2 Deployment Mode B: Current Market Dashboard

Requires:

- Current market-data provider.
- Current news provider.
- Valid publication timestamps.
- Data ingestion and quality checks.
- Model-compatible features.
- Validated inference pipeline.

Only forecasts supported by validated current data may be presented as current outputs.

## 14.3 Deployment Gate

If a suitable live provider cannot be established, the application must operate in historical replay or clearly labeled demonstration mode.

The project must not imply live forecasting simply because a dashboard is deployed.

---

# 15. Development Roadmap

The roadmap is organized around dependencies and quality gates rather than arbitrary calendar deadlines.

## Phase 0: Product and Research Specification

Deliverables:

- PRD v2.0.
- Target definitions.
- Research hypotheses.
- Prediction cutoff policy.
- Universe-selection methodology.
- Experiment design.
- Decision log.

Exit criteria:

The research questions and two target definitions are frozen.

## Phase 1: Data Feasibility and FNSPID Audit

Deliverables:

- FNSPID ingestion.
- Raw-data inspection.
- Timestamp-quality report.
- News deduplication audit.
- Price-data validation.
- Licensing assessment.
- Current-provider feasibility study.

Exit criteria:

Historical research data is classified, and operational data-source feasibility is established.

## Phase 2: Data Engineering

Deliverables:

- Market-data pipelines.
- News-data pipelines.
- Storage architecture.
- Data validation.
- Timestamp normalization.
- Data versioning.

Exit criteria:

Historical datasets can be reconstructed and validated.

## Phase 3: Forecasting Dataset Construction

Deliverables:

- Intraday range target.
- Overnight gap target.
- Event-label generation.
- Market features.
- News features.
- Point-in-time alignment.
- Leakage tests.

Exit criteria:

Both targets are reproducible and feature availability is demonstrably valid.

## Phase 4: Statistical Baselines

Deliverables:

- Historical persistence models.
- Rolling models.
- EWMA.
- HAR-style models.
- Event-probability baselines.
- Chronological evaluation.

Exit criteria:

Baseline performance is documented independently for range and gap targets.

## Phase 5: Market-Only Machine Learning

Deliverables:

- ML models for intraday range.
- ML models for overnight gap.
- Event classification models.
- Feature importance.
- Walk-forward evaluation.

Exit criteria:

Machine learning is compared against competitive statistical baselines.

## Phase 6: Multimodal Financial News Integration

Deliverables:

- News feature engineering.
- FinBERT implementation.
- News-only models.
- Market + News models.
- Ablation experiments.
- Incremental predictive-value report.

Exit criteria:

The contribution of news is evaluated separately for range and gap risk.

## Phase 7: Reliability and Robustness

Deliverables:

- Probability calibration.
- Prediction quantiles.
- Prediction interval evaluation.
- Distribution-shift analysis.
- Regime-specific reliability reports.
- Uncertainty experiments.

Exit criteria:

Forecast reliability is evaluated independently from predictive error.

## Phase 8: Dashboard and API

Deliverables:

- Equity overview.
- Risk cards.
- News intelligence.
- Historical replay.
- Reliability analysis.
- Prediction API.
- Watchlist.

Exit criteria:

Users can complete the core risk-analysis workflow.

## Phase 9: Deployment and Monitoring

Deliverables:

- Deployed historical application.
- Current-data integration, subject to provider feasibility.
- Automated ingestion.
- Prediction logging.
- Model registry.
- Monitoring.
- Documentation.

Exit criteria:

The application operates reproducibly in its declared deployment mode.

## Phase 10: Final Research and Product Evaluation

Deliverables:

- Final experimental report.
- Model comparison.
- News contribution analysis.
- Reliability assessment.
- Limitations documentation.
- Demonstration.
- Reproducibility instructions.

Exit criteria:

All product claims are supported by documented evidence.

---

# 16. Project Success Criteria

MarketPulse success must be evaluated across four dimensions.

## 16.1 Data Success

- FNSPID is successfully ingested and audited.
- Raw timestamps are preserved.
- News classifications are reproducible.
- Price data passes integrity checks.
- The research universe is documented.
- Data limitations are visible.

## 16.2 Research Success

- Both forecasting targets are implemented.
- Suitable statistical baselines are established.
- Market-only and multimodal models are compared.
- News contributions are independently measured.
- Performance differences are statistically assessed.
- Reliability is evaluated.
- Negative results are documented.

## 16.3 Product Success

- Dashboard supports both risk targets.
- Users can inspect supporting financial news.
- Historical replay works.
- Forecasts are traceable to model versions.
- Reliability information is accessible.
- Current versus historical data modes are clearly distinguished.

## 16.4 Engineering Success

- Data pipelines are modular.
- Model training is reproducible.
- Prediction APIs are functional.
- Application deployment works.
- Credentials are protected.
- Monitoring and error handling exist.
- Documentation is sufficient for independent reproduction.

No arbitrary predictive-accuracy or ECE threshold should be claimed before the baseline experiments establish a defensible reference.

---

# 17. Key Risks and Mitigation

| Risk                                    | Severity | Mitigation                                             |
| --------------------------------------- | -------- | ------------------------------------------------------ |
| FNSPID timestamp uncertainty            | Critical | Mandatory row-level audit and timestamp classification |
| FNSPID historical coverage ends in 2023 | High     | Separate current data provider                         |
| Invalid historical news alignment       | Critical | Conservative eligibility and sensitivity experiments   |
| Survivorship bias                       | High     | Point-in-time universe construction                    |
| Market-data inconsistency               | High     | Corporate-action and OHLC validation                   |
| News duplication                        | High     | Exact and near-duplicate detection                     |
| Limited incremental value of news       | High     | Predefined comparisons and honest negative results     |
| Rare unusual events                     | High     | Event-frequency analysis and appropriate metrics       |
| Model overfitting                       | High     | Chronological testing and locked test period           |
| Poor calibration                        | High     | Independent calibration and reliability testing        |
| Distribution shift                      | High     | Rolling performance and calibration monitoring         |
| Excessive implementation complexity     | High     | Modular architecture and phased delivery               |
| Current provider limitations            | High     | Historical replay fallback                             |
| Licensing restrictions                  | High     | Provider and redistribution review                     |

---

# 18. Open Decisions and Required Validation

The following remain unresolved and must not be silently converted into implementation assumptions.

| Decision                                   | Status       |
| ------------------------------------------ | ------------ |
| Historical research universe               | To finalize  |
| Current market-data provider               | To evaluate  |
| Current financial-news provider            | To evaluate  |
| FNSPID eligible-record criteria            | To validate  |
| FNSPID date-level lag policy               | To validate  |
| Exact final cutoff implementation          | To freeze    |
| Event threshold sensitivity                | To evaluate  |
| Minimum historical observations            | To establish |
| Feature lookback periods                   | To finalize  |
| Training/validation/calibration/test dates | To freeze    |
| Statistical baseline configurations        | To implement |
| ML architecture                            | To evaluate  |
| Calibration approach                       | Experimental |
| Distribution-shift methodology             | Experimental |
| Deployment infrastructure                  | To finalize  |

All decisions must be entered in a decision log with alternatives, selected options, justification, evidence, and date finalized.

---

# 19. Definition of Done

MarketPulse v2.0 is considered complete when the following requirements are satisfied.

## Data

- [ ] FNSPID ingestion is functional.
- [ ] FNSPID timestamp audit is complete.
- [ ] Timestamp-quality classifications are implemented.
- [ ] Current data sources have been evaluated.
- [ ] Market-data integrity checks work.
- [ ] News deduplication works.
- [ ] Data provenance is traceable.
- [ ] Licensing requirements are documented.

## Forecasting

- [ ] Intraday range target is implemented.
- [ ] Overnight gap target is implemented.
- [ ] Event thresholds are reproducible.
- [ ] Market features are documented.
- [ ] News features are documented.
- [ ] No future information enters the prediction pipeline.

## Modeling

- [ ] Statistical baselines are established.
- [ ] Market-only ML models are implemented.
- [ ] News-only experiments are implemented.
- [ ] Market + News models are implemented.
- [ ] Continuous forecasts are evaluated.
- [ ] Event probabilities are evaluated.
- [ ] Multimodal incremental value is investigated.
- [ ] Negative results are documented.

## Reliability

- [ ] Calibration is evaluated.
- [ ] Prediction uncertainty is assessed.
- [ ] Prediction intervals are evaluated where implemented.
- [ ] Distribution-shift analysis is completed.
- [ ] Forecast warnings are implemented.

## Product

- [ ] Dashboard overview works.
- [ ] Equity detail pages work.
- [ ] Range and gap risk are displayed separately.
- [ ] Financial news is accessible.
- [ ] Historical replay works.
- [ ] Reliability diagnostics are visible.
- [ ] Prediction API is functional.

## Deployment

- [ ] Historical research mode is deployed.
- [ ] Current-data integration is validated or clearly marked unavailable.
- [ ] Model versions are traceable.
- [ ] Monitoring is functional.
- [ ] Credentials are protected.
- [ ] Documentation supports reproduction.

---

# 20. Final Product Definition

MarketPulse is a multimodal financial machine learning platform that forecasts next-session intraday price-range risk and overnight price-gap risk across US equities.

It combines historical market information with financial news to investigate incremental predictive value and produce uncertainty-aware risk estimates.

Its two primary forecasting targets remain mathematically and operationally separate.

Its central research contribution is the investigation of whether financial news improves market-risk forecasting beyond market-only approaches.

Its secondary research contribution is the evaluation of predictive reliability under changing financial-market conditions.

Its primary user-facing output is an interactive market-risk dashboard supported by a reproducible historical research pipeline and a deployable prediction architecture.

**MarketPulse North Star:**

Build a transparent, reproducible, multimodal market-risk intelligence platform that does not merely forecast potential price movements, but evaluates the information value and reliability of those forecasts.

---

# 21. Reference Materials

1. Dong, Z., Fan, X., and Peng, Z. (2024). [FNSPID: A Comprehensive Financial News Dataset in Time Series](https://arxiv.org/abs/2402.06698).
2. [Official FNSPID GitHub repository](https://github.com/Zdong104/FNSPID_Financial_News_Dataset).
3. Takham et al. (2026). [When Low Response Does Not Mean No Effect: A Methodological Audit of Response-Derived Weak Supervision for Financial News](https://www.mdpi.com/2504-4990/8/12/425).

---

**Document End**
**MarketPulse PRD v2.0**
**Status: Design direction established. Technical validation required before full implementation.**
