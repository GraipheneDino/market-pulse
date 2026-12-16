# MarketPulse: Project Guide

> **Document status:** Working project specification  
> **Project type:** Applied machine learning / financial risk intelligence  
> **Market focus:** US equities  
> **Forecast horizon:** Next trading day  
> **Primary inputs:** Historical market data and financial news  
> **Last updated:** 29 November 2026

The manual market-only pilot has an adopted specification for CAT and KO. The open Phase 0 gate is independent reproduction of the labels from permitted, point-in-time market records. The dated review records the evidence and the work needed to start Phase 1. [Phase 0 review](reports/audits/PHASE_0_REVIEW_2026-11-29.md)

---

## 1. Executive summary

**MarketPulse is a news-driven market-risk intelligence platform for US equities.** Its purpose is to estimate how volatile a stock may be during the next trading day and how likely it is to experience an unusually large market movement.

The first version is a focused applied-ML product, not a claim to have developed a new financial theory or a fully autonomous trading system. It combines historical market behaviour with information extracted from financial news, turns those inputs into leakage-safe features, and produces interpretable risk estimates that can help a user decide which stocks deserve closer attention.

The two central prediction tasks are:

1. **Next-day volatility forecasting:** Estimate the magnitude of volatility for the next trading session.
2. **Unusual-movement risk classification:** Estimate the probability of `vol_event_nextday`, an unusually wide next regular session relative to the stock’s recent range history.

MarketPulse is intended to answer a risk question, not a directional question. Its primary output is not “Will this stock go up or down?” but rather “How much movement should be expected, and how unusually large could that movement be?”

A central engineering and modelling requirement is **no look-ahead leakage**: every feature used for a forecast must have been available at the time that forecast would actually have been generated.

---

## 2. Project goals and non-goals

### 2.1 Main goals

- Forecast next-trading-day volatility for selected US equities.
- Estimate the probability of an unusually large next-day movement.
- Test whether financial news adds useful information beyond historical market data alone.
- Build a reproducible data pipeline that can be run from Indonesia without relying on access to a US brokerage account.
- Evaluate predictions with chronological, realistic out-of-sample testing.
- Communicate uncertainty and model limitations instead of presenting estimates as certainties.
- Build a usable product interface that turns model outputs into understandable risk information.

### 2.2 Non-goals for the initial version

- Predicting exact next-day prices or guaranteed price direction.
- Automatically placing trades or connecting to a brokerage account to execute trades.
- Claiming that news sentiment causes a price movement.
- Optimising a portfolio or recommending a personalised allocation.
- Building a large deep-learning model before simpler baselines have been evaluated.
- Claiming research novelty merely because multiple data sources or ML models are combined.

These boundaries keep the first release achievable and make it easier to evaluate whether the system genuinely works.

---

## 3. Users and intended use

### Primary user

The pilot user is an equity analyst who reviews CAT and KO before the next regular US session to decide which stock merits further research. The eventual product may also serve self-directed investors and other market observers.

### Example user questions

- Which stocks in my watchlist have the highest forecast volatility for the next trading day?
- Which stocks have an elevated probability of an unusually large move?
- Has the model's risk estimate changed materially from yesterday?
- Is the risk estimate mainly associated with recent market behaviour, an increase in news activity, or the content of recent news?
- How reliable have the model's forecasts been in similar market conditions?

### Intended-use boundary

MarketPulse should be presented as an **information and risk-monitoring tool**, not as personalised financial advice or a buy/sell signal. Users should be able to inspect the forecast date, the underlying data timestamp, uncertainty, and known data limitations.

---

## 4. Prediction design

### 4.1 Forecast unit and timing

The basic observation is a **ticker at a forecast timestamp**.

For example, a forecast generated after the close of trading day `t` predicts risk for the next trading session, `t+1`. The system must define a precise prediction cutoff in US Eastern Time and store it with every prediction.

The adopted pilot uses these timing rules.

- Build the day's market features after the regular trading session has ended.
- The market-only pilot excludes news. For later news use, publication, receipt, durable availability and any embargo release must all qualify by the cutoff.
- Generate the forecast for the next US trading session, not simply the next calendar date.
- Store timestamps in UTC internally while retaining the original source timestamp and the US Eastern Time interpretation.

The cutoff is 18:00:00 America/New_York on each regular origin session, including early closes. Input availability at that instant qualifies. A regular close at or after cutoff withholds issuance. Deliver strictly before the next bound regular open. [Forecast policy](configs/forecast.yaml)

### 4.2 Task A: next-day volatility regression

**Objective:** Estimate the magnitude of price variation during the next trading session.

A forecast record uses the following continuous target name.

```text
rth_range_nextday
```

The analyst sees the expected relative range conditional on a verifiable traded session. The observed target is `(H − L) / L` using the qualifying consolidated regular-session high and low in USD. It is a fraction of the session low. A value of 0.05 means a 5% range. It excludes overnight movement. Access to data capable of measuring it is under review. [Target specification](docs/phase-0/PHASE_0_SPEC.md#next-session-risk-target-and-event-label)

The original target comparison considered four measures.

- **Absolute close-to-close return:** A simple first proxy for the magnitude of the next move.
- **Squared return:** Useful in some statistical volatility formulations, although it can be sensitive to extreme observations.
- **High-low range estimator:** Uses the session's high and low and can capture intraday variation that close-to-close returns miss.
- **Realised volatility:** Preferable when sufficiently granular intraday data is available and can be obtained consistently.

For a first end-to-end version, choose one target that the available data can support reliably. Document its formula, units, and limitations. Do not call a daily absolute return “realised volatility” unless the definition actually supports that name.

### 4.3 Task B: unusual-movement classification

**Objective:** Estimate the probability that the next session's movement or volatility will be unusually large.

The observed binary label is

```text
vol_event_nextday
```

where `1` represents an unusual-movement event and `0` represents a non-event.

Freeze the 54th smallest range from the same issue’s 60 consecutive completed venue sessions available at origin. The target session is an event when its relative range strictly exceeds that threshold. Equality gives zero. A missing reference slot makes the event unknown. The continuous target can still be observed in that case. Score the first outcome vintage at the actual close plus 24 elapsed hours. [Label contract](docs/phase-0/PHASE_0_SPEC.md#binary-event-and-historical-reference)

Important rules:

- Never calculate a threshold using the full dataset before splitting it into training and test periods.
- Recalculate the pilot’s 60-session threshold at each forecast origin using eligible versions of those exact session records.
- Record the threshold and reference window used for every label.
- Check whether the event rate is so low that class imbalance dominates the task.
- Version the target definition and rerun affected comparisons if a later study adopts a different event.

### 4.4 Relationship between the tasks

The regression and classification tasks complement each other:

- Regression gives a continuous estimate of expected risk magnitude.
- Classification gives an easily interpreted probability of crossing an unusual-movement threshold.

They should be evaluated independently. A model can perform well at ranking high-volatility days while being poorly calibrated on event probabilities, or vice versa.

---

## 5. Data strategy

MarketPulse needs two primary data families: market data and financial news.

### 5.1 Historical market data

Potential fields include:

| Field | Purpose |
|---|---|
| `timestamp` / `date` | Identify the trading session and align sources |
| `ticker` | Identify the equity |
| `open`, `high`, `low`, `close` | Price and range information |
| `adjusted_close` | Historical returns adjusted for relevant corporate actions, where available |
| `volume` | Trading activity |
| `trade_count` / `vwap` | Optional richer market-activity information, if consistently available |

Derived market features may include:

- Simple and log returns over multiple historical windows.
- Rolling standard deviation of returns.
- Exponentially weighted volatility estimates.
- High-low range features.
- Volume changes and volume relative to a historical average.
- Gap features between the previous close and current open.
- Lagged volatility and lagged absolute returns.
- Market or sector context, if the data pipeline can support it without introducing unnecessary complexity.

Use adjusted prices appropriately for return calculations. Preserve raw source values as well as cleaned values so that transformations can be audited.

### 5.2 Financial news

News is intended to add an information layer that is not fully represented by historical price and volume data.

Useful raw fields include:

| Field | Purpose |
|---|---|
| `article_id` | Stable article identifier, where available |
| `published_at` | Original publication timestamp |
| `source` | Publisher or data provider |
| `headline` | Headline text |
| `summary` / `body` | Additional article text, subject to licensing and availability |
| `url` | Traceability, where permitted |
| `ticker` / entity mapping | Identify which companies an article concerns |

Potential news-derived features include:

- Number of relevant articles published in a defined time window.
- Positive, negative, and neutral sentiment measures.
- Aggregated sentiment over a ticker-day window.
- Change in news volume relative to a historical baseline.
- Topic or event categories, such as earnings, guidance, litigation, product announcements, or macroeconomic developments.
- Text-embedding features, as a later enhancement.

A sentiment score is not a ground-truth measure of whether a story is financially important. News volume, relevance, novelty, and event type may be as useful as sentiment polarity.

### 5.3 Source-selection principles

The project has not committed to a final market-data or news-data vendor. Select sources according to:

1. **Access from Indonesia:** Can the project retrieve the data from Indonesia without geographic or account restrictions that make the workflow impractical?
2. **API access versus brokerage access:** Data API eligibility and brokerage-account eligibility are different questions. MarketPulse's research and product pipeline should not require the user to open or fund a brokerage account.
3. **Historical depth:** Is sufficient historical data available for training and time-based evaluation?
4. **Coverage:** Are the required tickers and dates covered consistently?
5. **Timestamp quality:** Are publication and market timestamps precise enough to enforce the forecast cutoff?
6. **Reproducibility:** Can the same data be retrieved again, or can a permitted local snapshot be retained?
7. **Rate limits and cost:** Can the planned data volume be handled within the available free tier or project budget?
8. **Licensing:** Do the terms permit local storage, model training, derived features, and display in a project demo?
9. **Corporate actions and ticker changes:** Can historical prices be adjusted and symbol changes handled correctly?

**Important Alpaca note:** Brokerage eligibility for an Indonesian resident should not be treated as proof that its market-data APIs are inaccessible, and market-data API access should not be treated as proof that a brokerage account can be opened. These need to be checked separately against the provider's current terms. The project should remain independent of brokerage execution regardless.

### 5.4 FNSPID and alternative datasets

FNSPID has previously been considered as a possible financial-news and stock-price dataset. It may be useful for prototyping or for a reproducible research experiment, but it should not be assumed to be the final production source without checking:

- Date coverage and ticker coverage.
- Whether timestamps are sufficiently precise for the prediction cutoff.
- Whether the data is complete and consistently aligned.
- Whether article text, metadata, and price records can be used under the dataset's terms.
- Whether its historical period is representative enough for the intended evaluation.

Compare any static dataset with live or periodically refreshed APIs before choosing a long-term pipeline. A dataset that is convenient for experiments is not automatically suitable for a live product.

### 5.5 Data storage and reproducibility

A practical development setup is to store raw and processed data separately, preferably in Parquet files for tabular historical data.

Suggested convention:

```text
 data/
   raw/
     market/
     news/
   interim/
   processed/
   features/
   labels/
```

Raw data should be immutable where practical. Cleaning and feature-generation steps should create new outputs rather than silently overwriting source data. Large raw datasets, API keys, and licensed article text should not be committed to a public Git repository.

---

## 6. Leakage prevention and data integrity

Leakage prevention is one of MarketPulse's most important design requirements. A model can appear impressive while relying on information that would not have been available in real use.

### 6.1 Core rule

For a forecast made at timestamp `T`, every input feature must be derived only from information available at or before `T`.

### 6.2 Common leakage risks

- Using an article's date but ignoring its actual publication time.
- Including articles published after the prediction cutoff.
- Joining news to a trading day using calendar date alone, especially around after-hours periods and time-zone changes.
- Computing rolling statistics with future rows included.
- Calculating event thresholds using the full dataset.
- Scaling or imputing data using statistics calculated on the full dataset.
- Randomly splitting time-series rows into train and test sets.
- Using revised or adjusted data without understanding when the adjustment became available.
- Accidentally including the target day's high, low, close, or volume in features for a forecast made before that session.
- Allowing duplicate articles or repeated data downloads to inflate news-volume features.

### 6.3 Required controls

- Keep source timestamps and the system's ingestion timestamps.
- Define one forecast cutoff and test it explicitly.
- Use point-in-time joins for market and news data.
- Fit scalers, imputers, feature selectors, and thresholds on training data only.
- Use chronological walk-forward or expanding-window evaluation.
- Add unit tests for feature timestamps and label alignment.
- Log data version, feature version, model version, and forecast timestamp for every prediction.

A useful test is: **Could the production system really have known this value at the exact time the prediction claims to have been made?** If the answer is no or uncertain, exclude it until the timing is resolved.

---

## 7. Modelling strategy

Start with models that are understandable and provide a meaningful baseline. More complex methods should be introduced only when they improve out-of-sample performance or solve a clear product problem.

### 7.1 Baselines

For volatility regression:

- Historical volatility persistence: use a recent volatility estimate as the forecast.
- Rolling-window or exponentially weighted volatility estimate.
- A simple statistical volatility model, such as GARCH(1,1), if the implementation and assumptions are understood.

For event classification:

- Historical event-frequency baseline.
- Logistic regression using a small, leakage-safe feature set.

Baselines are essential. A complex model that does not outperform a simple persistence forecast is not yet adding demonstrated value.

### 7.2 Candidate machine-learning models

Possible models, in a sensible progression:

1. Linear regression / Ridge / Elastic Net for regression.
2. Logistic regression for classification.
3. Random Forest as a non-linear baseline.
4. Gradient-boosted decision trees, such as XGBoost, LightGBM, or scikit-learn's HistGradientBoosting, if available and suitable.

The exact model library is not fixed. Keep the first modelling pipeline small enough to debug and explain.

### 7.3 News modelling progression

A staged approach avoids making the project unnecessarily difficult:

**Stage 1: Structured news features**  
Article count, source count, sentiment aggregates, and time-window features.

**Stage 2: Text features**  
TF-IDF or another lightweight text representation, with careful feature aggregation by ticker and forecast timestamp.

**Stage 3: Semantic representations**  
Pre-trained text embeddings or a finance-oriented language model, evaluated against the structured-feature baseline.

**Stage 4: Event-aware news analysis**  
Classify material event types and assess whether event categories improve risk forecasts beyond generic sentiment.

Do not assume that a larger language model will improve the forecast. Test the incremental value of each added layer.

### 7.4 Ablation experiments

At minimum, compare:

- Market data only.
- News features only, where meaningful.
- Market data plus news.

This answers the key product question: **Does adding news improve next-day risk estimation beyond historical market information alone?**

Further ablations can compare article count, sentiment, event categories, and text embeddings separately.

---

## 8. Evaluation framework

MarketPulse must be evaluated as a time-series forecasting system, not as a randomly shuffled tabular classification exercise.

### 8.1 Time-based splits

Use chronological splits, for example:

- Train on an earlier period.
- Validate on a later period for model and hyperparameter selection.
- Test on a still later, untouched period.

Once the basic pipeline works, use walk-forward evaluation: train on data up to a point, predict the next block, advance the date, and repeat. This better represents how the system would operate over time.

Do not select the final model repeatedly on the test period.

### 8.2 Regression metrics

For next-day volatility forecasts, consider:

- **MAE:** Average absolute forecast error; relatively easy to interpret.
- **RMSE:** Penalises large forecast errors more strongly.
- **QLIKE:** A commonly used loss for volatility forecasting when its assumptions and input definitions are handled correctly.
- **Rank correlation / ranking checks:** Useful if the product needs to prioritise the riskiest stocks rather than produce perfectly scaled forecasts.

Report metric values against the simple persistence baseline. Also inspect error by ticker, time period, and volatility regime.

### 8.3 Classification metrics

For unusual-movement probability:

- **PR-AUC:** Particularly useful when unusual events are relatively rare.
- **ROC-AUC:** Measures ranking ability across thresholds, but can look reassuring even when rare-event performance is weak.
- **Brier score:** Measures probabilistic prediction error.
- **Log loss:** Penalises confident incorrect probabilities.
- **Precision and recall:** Show the trade-off between catching events and generating false alarms.
- **Calibration analysis:** Checks whether events assigned a given probability occur at approximately that frequency.

Accuracy alone is not an adequate metric for an imbalanced event-prediction problem.

### 8.4 Calibration and uncertainty

A probability of 0.70 should mean something empirically: across comparable forecasts assigned probabilities near 0.70, the event should occur roughly 70% of the time over a sufficiently large sample.

Use reliability diagrams and a proper scoring rule such as Brier score or log loss. If calibration is poor, consider calibration methods such as Platt scaling or isotonic regression, fitted on a validation period and applied without test leakage.

For volatility regression, consider prediction intervals or uncertainty ranges later. Do not present a point estimate as if it were exact.

### 8.5 Robustness checks

Evaluate performance across:

- Different time periods and market regimes.
- High- and low-volatility environments.
- Different ticker groups or liquidity levels.
- Earnings and major-news periods versus ordinary sessions.
- Different event thresholds.
- Different news-source coverage levels.

Track changes in feature distributions and model performance. A model that works only in one historical period may not be reliable in future conditions.

---

## 9. Reliability and distribution shift

Reliability has been an important research interest behind MarketPulse. It should be retained as a product-quality principle even if the initial project is not framed as an academic research paper.

Financial markets change over time. Relationships between news, volume, price movement, and volatility may weaken or reverse. This is a form of distribution shift.

Practical reliability work can include:

- Monitor prediction errors and calibration over time.
- Compare current feature distributions with the training distribution.
- Identify periods where the model's confidence is not supported by recent performance.
- Report model coverage and missing-data conditions.
- Re-evaluate after major changes to data providers, feature definitions, or ticker coverage.
- Keep a simple baseline available as a reference when the ML model behaves unexpectedly.

### Possible advanced extension: conformal inference

Conformal methods were previously considered as a potential research-oriented extension. They could be explored to construct prediction intervals or uncertainty sets, but ordinary conformal guarantees do not automatically hold under arbitrary time dependence or distribution shift. A time-series-appropriate method and careful evaluation would be needed.

Treat conformal inference as an advanced extension, not a dependency for the first working product.

---

## 10. Product output and user interface

A useful first dashboard could have three main views.

### 10.1 Watchlist overview

For each ticker, show:

- Ticker and company name.
- Forecast date and generation timestamp.
- Predicted next-day volatility.
- Probability of an unusual next-day movement.
- A clear risk category, derived from documented thresholds.
- Data freshness or data-quality status.

### 10.2 Ticker detail

Show:

- Recent historical price and volatility context.
- Model forecast versus realised outcome over time.
- Recent relevant news with source and publication time.
- A compact breakdown of the main model inputs or feature contributions.
- Forecast uncertainty and recent model reliability.

Feature contributions should be described as model associations or influential inputs, not proof of causation.

### 10.3 Model health

Show:

- Recent regression and classification metrics.
- Calibration status.
- Baseline comparison.
- Data availability and missingness.
- Last successful pipeline run and model version.
- Any detected data or performance drift.

### 10.4 Example prediction record

The following is a schema illustration, not a real forecast:

```json
{
  "ticker": "EXAMPLE",
  "forecast_origin": "2026-11-18T21:30:00Z",
  "target_session": "2026-11-19",
  "predicted_nextday_volatility": null,
  "probability_vol_event_nextday": null,
  "risk_category": "not_available",
  "model_version": "baseline-0.1",
  "feature_version": "features-0.1",
  "data_quality": "pending_validation"
}
```

The actual schema should include the volatility definition and units, event-threshold version, data cutoff, and any uncertainty estimates.

---

## 11. Suggested technical architecture

A modular architecture will make it easier to test each part independently.

```text
Market data providers ─┐
                       ├─> Ingestion and validation
News providers ────────┘             │
                                     v
                           Raw data storage
                                     │
                                     v
                       Cleaning and entity mapping
                                     │
                                     v
                       Point-in-time feature building
                                     │
                         ┌───────────┴───────────┐
                         v                       v
                  Volatility labels       Event labels
                         │                       │
                         └───────────┬───────────┘
                                     v
                         Training and validation
                                     │
                                     v
                          Model evaluation/registry
                                     │
                                     v
                          Next-session inference
                                     │
                                     v
                       API or batch prediction output
                                     │
                                     v
                             Dashboard
                                     │
                                     v
                       Monitoring and feedback
```

### Suggested stack

These are recommendations, not locked-in choices:

| Layer | Practical starting point |
|---|---|
| Language | Python |
| Data handling | pandas or Polars, NumPy |
| Storage | Parquet files; SQLite or DuckDB for local analysis |
| ML | scikit-learn; add a boosting library only when needed |
| Statistical models | `arch` or another maintained package, if using GARCH |
| NLP | scikit-learn text tools first; embeddings later |
| Experiment tracking | CSV/JSON logs initially; MLflow or similar if experiment volume grows |
| API | FastAPI, if a separate prediction service is needed |
| Dashboard | Streamlit for a fast first product interface |
| Testing | pytest |
| Version control | Git and GitHub |

Do not build every infrastructure component at the start. A reproducible local pipeline and a simple dashboard are enough for an MVP.

---

## 12. Suggested repository structure

```text
marketpulse/
├── README.md
├── pyproject.toml
├── .gitignore
├── configs/
│   ├── data_sources.yaml
│   ├── universe.yaml
│   └── model_config.yaml
├── data/
│   ├── raw/                 # ignored by Git
│   ├── interim/             # ignored by Git where large/licensed
│   ├── processed/           # ignored or sample-only
│   └── README.md             # documents how to obtain data
├── docs/
│   ├── PROJECT_SPEC.md
│   ├── DATA_DICTIONARY.md
│   ├── MODEL_CARD.md
│   └── EXPERIMENT_LOG.md
├── notebooks/
│   ├── 01_data_audit.ipynb
│   ├── 02_market_features.ipynb
│   ├── 03_baseline_models.ipynb
│   └── 04_news_features.ipynb
├── src/
│   └── marketpulse/
│       ├── data/
│       ├── features/
│       ├── labels/
│       ├── models/
│       ├── evaluation/
│       ├── inference/
│       ├── monitoring/
│       └── app/
├── scripts/
│   ├── download_market_data.py
│   ├── ingest_news.py
│   ├── build_dataset.py
│   ├── train.py
│   └── generate_forecasts.py
├── tests/
│   ├── test_timestamps.py
│   ├── test_feature_leakage.py
│   ├── test_labels.py
│   └── test_data_validation.py
└── reports/
    └── figures/
```

Keep API keys in environment variables or a local secrets file that is excluded from Git. Do not commit personal credentials, licensed raw news data, or large generated datasets.

---

## 13. Development roadmap

This is the high-level product roadmap. For phase numbers and sign-off, use the detailed checklist. Its Phase 1 qualifies providers and Phase 2 builds ingestion. A bounded access probe can supply missing Phase 0 evidence before formal progression. [Execution checklist](MarketPulse_Phase_Checklist_and_Assurance_Plan.md)

### Phase 0: Freeze the project specification

**Deliverables**
- A written volatility target definition.
- A written unusual-event definition.
- A chosen forecast cutoff and target-session convention.
- A small initial ticker universe.
- A shortlist of data providers and a source-access audit.

**Exit condition:** The project can explain exactly what it predicts, when it predicts it, and which information it is allowed to use.

### Phase 1: Data audit and reproducible ingestion

**Tasks**
- Retrieve a small sample of US equity market data.
- Retrieve or load a sample of financial news.
- Inspect timestamp formats, gaps, duplicates, ticker mapping, and historical coverage.
- Document API access, rate limits, cost, and licensing.
- Store a reproducible raw snapshot or document exactly how to reproduce it.

**Exit condition:** Data can be fetched or loaded repeatedly and passes basic validation checks.

### Phase 2: Labels and market-only baseline

**Tasks**
- Implement the next-day volatility target.
- Implement the unusual-movement label.
- Write tests for date and timestamp alignment.
- Build simple historical and statistical baselines.
- Run chronological evaluation.

**Exit condition:** There is a trustworthy benchmark before ML or news integration.

### Phase 3: Market-data ML models

**Tasks**
- Create leakage-safe lagged and rolling features.
- Train simple regression and classification models.
- Compare with the baselines.
- Save model parameters, feature definitions, and evaluation results.

**Exit condition:** ML improves on at least one relevant baseline in a defensible out-of-sample evaluation, or the results clearly show where it does not.

### Phase 4: News integration

**Tasks**
- Map articles to tickers.
- Enforce the forecast cutoff for every article.
- Build article-count and sentiment features.
- Compare market-only and market-plus-news models.
- Run feature ablations.

**Exit condition:** The project can quantify whether news adds incremental predictive value.

### Phase 5: Calibration and reliability

**Tasks**
- Evaluate probability calibration.
- Inspect performance across different market periods and volatility regimes.
- Add drift and data-quality monitoring.
- Consider uncertainty intervals where appropriate.

**Exit condition:** The system communicates both forecast values and the limits of its reliability.

### Phase 6: Product interface

**Tasks**
- Build a watchlist dashboard.
- Add ticker-level forecast and news detail.
- Display timestamps, data freshness, and model version.
- Add a model-health view.

**Exit condition:** A user can understand what the system predicts, why the estimate changed, and how much confidence to place in it.

### Phase 7: Advanced research extensions

Possible extensions, only after the core system is validated:

- Time-series-aware conformal prediction or other uncertainty methods.
- More advanced news representations.
- Event-specific models.
- Cross-sectional learning across a broader equity universe.
- More systematic distribution-shift detection.
- A formal study of when news improves volatility forecasts and when it does not.

---

## 14. Mathematical and technical learning map

The project can serve as a structured learning path. The aim is to understand and justify the methods used, not to accumulate advanced techniques without a clear need.

| Topic | Why MarketPulse needs it |
|---|---|
| Descriptive statistics and distributions | Understand returns, outliers, skewness, and heavy tails |
| Probability and conditional probability | Interpret risk and event probabilities |
| Log returns and compounding | Construct consistent return series |
| Variance and standard deviation | Understand the basic concept of volatility |
| Rolling statistics and EWMA | Build historical volatility features and baselines |
| Quantiles and empirical distributions | Define unusual events using historical information |
| Covariance and correlation | Understand relationships between assets and features |
| Regression | Forecast a continuous volatility target |
| Classification | Estimate unusual-event probability |
| Optimisation and regularisation | Fit models without excessive complexity |
| Time-series validation | Evaluate future forecasts without random-split leakage |
| Calibration | Make probability outputs meaningful |
| Basic NLP | Convert news text into structured features |
| Data engineering and timestamp handling | Keep the system reproducible and leakage-safe |

A sensible learning order is: returns and volatility → probability and distributions → regression/classification → time-based evaluation → news feature engineering → calibration and reliability.

---

## 15. Risks and how to manage them

| Risk | Why it matters | Practical response |
|---|---|---|
| Data-provider restrictions | A source may be inaccessible, costly, rate-limited, or unsuitable for redistribution | Audit access, terms, coverage, and cost before building around it |
| Brokerage confusion | A brokerage account may be unavailable even when market-data access is possible | Keep the system data-only and check each permission separately |
| News timestamp problems | Incorrect timing can create look-ahead leakage | Preserve publication timestamps and enforce point-in-time joins |
| Poor ticker/entity mapping | Irrelevant articles can contaminate features | Validate mappings and measure coverage |
| Survivorship bias | Historical tests may omit failed or delisted companies | Document universe construction and include historical constituents where feasible |
| Class imbalance | A model may predict “no event” most of the time | Use PR-AUC, calibration, and threshold-aware analysis |
| Regime changes | Historical relationships may stop working | Use walk-forward evaluation and monitoring |
| Overfitting | Many models and features can create misleading results | Keep a final holdout and maintain simple baselines |
| Overclaiming news value | Correlation or sentiment is not causation | Use ablations and describe feature contributions carefully |
| Scope creep | Complex NLP and deployment can delay a validated model | Build the market-only baseline first, then add news incrementally |

---

## 16. Success criteria

MarketPulse should not be judged by the number of models, amount of code, or visual polish alone.

A credible first release should demonstrate that:

1. The target variables are explicitly defined and reproducible.
2. The input data is timestamped, validated, and legally usable for the intended purpose.
3. The feature pipeline prevents future information from entering a forecast.
4. The model is evaluated chronologically against meaningful baselines.
5. The regression and classification outputs are assessed with suitable metrics.
6. The probability output is checked for calibration.
7. The project measures whether news adds value over market-only information.
8. The interface communicates forecast timing, data quality, and uncertainty.
9. Results can be reproduced from documented data and code versions.
10. Limitations and failed experiments are recorded rather than hidden.

There is no performance number that should be promised in advance. The project should report actual results, including cases where a more complex model fails to outperform a baseline.

---

## 17. Current decisions and open questions

### Established project direction

- The project is focused on **US equities**.
- The main horizon is the **next trading day**.
- The core outputs are **next-day volatility** and **probability of an unusual market movement**.
- The product combines **historical market data and financial news**.
- The emphasis is on **risk intelligence**, not price-direction prediction.
- **Leakage-free evaluation** is a non-negotiable requirement.
- The current direction is a practical, product-style applied-ML project. A research-grade treatment may be added later, but it is not required for the first version.
- Data should be reproducible and usable from Indonesia; a US brokerage account should not be a project dependency.

### Adopted for the pilot

The 20 November 2026 decision fixes the prospective two-issue roster, 18:00 New York origin, relative-range and event definitions, schema 0.1.0 and the protected 2027 trial dates. The simple comparator definitions are recorded in the evaluation protocol. [Decision log](docs/phase-0/DECISION_LOG.md) · [Evaluation protocol](docs/phase-0/PHASE_0_SPEC.md#benchmarks-at-each-origin)

### Open choices and evidence

- Market-data provider and news-data provider.
- Whether FNSPID is used for initial experiments, a benchmark, or not at all.
- Exact market-data and news-data coverage periods.
- Availability of qualifying price records, cutoff receipts and the first scoring vintage for the adopted targets.
- Final ML model family and evidence of incremental performance.
- News representation for the first news-enabled model.
- Dashboard design and deployment target.
- Budget, API usage limits, and refresh frequency.

These decisions should be resolved in the order shown in the development roadmap. Avoid locking into a vendor or model before verifying that the data and target definitions are sound.

---

## 18. Recommended immediate next steps

1. Obtain a permitted CAT or KO sample with 60 consecutive history sessions, the following target, and evidence of which versions were usable at the forecast and scoring cutoffs. [Source audit](docs/DATA_SOURCE_AUDIT.md)
2. Replay the labels independently and reconstruct one full and one partially available forecast. Record the result at the Phase 0 gate. [Dated review](reports/audits/PHASE_0_REVIEW_2026-11-29.md)
3. On a Phase 0 pass, complete the market and news provider audit from the intended Indonesian environment. The handoff gives the sample requests, evidence to retain and Phase 1 exit criteria. [Phase 1 handoff](docs/phase-0/PHASE_1_HANDOFF.md)

---

## 19. Project positioning

A clear description for a portfolio or project page could be:

> **MarketPulse is a news-driven risk intelligence platform for US equities that uses historical market behaviour and financial news to forecast next-trading-day volatility and estimate the probability of unusually large market movements. The system is designed around point-in-time data, leakage-free evaluation, calibrated risk probabilities, and transparent model monitoring.**

When presenting the project, distinguish between:

- **Implemented:** features and results that exist in the current codebase and have been tested.
- **Evaluated:** methods that have been tested on a documented out-of-sample period.
- **Planned:** features that are part of the roadmap but have not yet been built.

Do not describe planned functionality as completed, and do not report model performance until it has been measured on a properly held-out chronological test period.

---

## 20. Glossary

- **Volatility:** A measure of the magnitude of price variation over a period. It does not, by itself, indicate direction.
- **Realised volatility:** Volatility calculated from observed returns over a specified period, often using higher-frequency returns where available. The exact estimator must be stated.
- **Event label:** A binary target indicating whether a defined unusual-movement condition occurred.
- **Forecast origin:** The time at which the prediction is made.
- **Target session:** The future trading session that the forecast concerns.
- **Look-ahead leakage:** The accidental use of information that would not have been available at the forecast origin.
- **Walk-forward validation:** A time-series evaluation method that repeatedly trains on past data and predicts a later period.
- **Calibration:** Agreement between predicted probabilities and observed event frequencies.
- **Distribution shift:** A change in the data or relationships between inputs and outcomes over time.
- **Ablation:** An experiment that removes one component, such as news features, to measure its incremental contribution.

---

*This document is the current working specification, not a record that every proposed component has already been implemented. Update the “Current decisions and open questions” and development roadmap as the project evolves.*
