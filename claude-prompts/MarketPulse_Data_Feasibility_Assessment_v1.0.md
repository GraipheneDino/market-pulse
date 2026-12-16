# MarketPulse Data Feasibility Assessment

**Version:** 1.0  
**Assessment date:** 16 December 2026  
**Project:** MarketPulse PRD v2.0  
**Status:** Conditional GO for data-pipeline prototyping; HOLD on strict historical news-predictability claims until timestamp and provenance gates pass.

## 1. Executive decision

MarketPulse v2.0 is technically feasible with daily US equity OHLCV and financial-news data. The selected targets do not require intraday tick or minute data:

- Intraday range: `log(high / low)` for the next regular trading session.
- Overnight gap magnitude: `abs(log(next_open / previous_close))`.

Daily OHLC bars are sufficient to construct both labels. Minute-level data may be useful for later diagnostic research, but should not be a prerequisite for the first implementation.

The recommended initial data architecture is:

1. **FNSPID:** mandatory historical research dataset, ingested and audited. Use it for historical NLP and descriptive experiments; only use news in predictive experiments under a clearly stated lag policy because most US records do not have intraday publication times.
2. **Massive:** strongest candidate for a unified external source of daily OHLCV and timestamped financial-news records. Run a free-plan pilot first; consider the $29/month individual Starter tier only if the pilot passes and five years of history is sufficient. Consider the $79/month Developer tier only if the extra historical market-data window is actually needed.
3. **Tiingo:** useful alternative to investigate for current news collection because it provides both source-reported `publishedDate` and provider-recorded `crawlDate`. Its individual news history is limited to three months, and its individual plans are marked internal-use-only, which restricts its suitability for a public dashboard.
4. **SEC EDGAR:** optional supplementary source for corporate filings and disclosures, not a replacement for general financial news.

The key unresolved issue is not whether data exists. It is whether each historical news item can be proven to have been available to the forecaster by the declared cutoff. A publication timestamp alone is not necessarily a first-availability timestamp.

## 2. Target-data requirements

### 2.1 Intraday range

For security `i` on session `t+1`:

`range_next = ln(high[t+1] / low[t+1])`

Required data: next-session regular-hours Open, High, Low, Close, trading date, ticker, and a documented adjustment policy.

### 2.2 Overnight gap

For security `i`:

`gap_next = abs(ln(open[t+1] / close[t]))`

Keep the signed gap as a separate diagnostic:

`signed_gap_next = ln(open[t+1] / close[t])`

Required data: previous regular-session close and next regular-session open, with corporate-action information.

### 2.3 Corporate-action treatment

- Split adjustments are mandatory. A stock split must not be interpreted as an economic overnight gap.
- Cash-dividend ex-dates must be flagged. Retain the raw price gap and calculate a dividend-aware diagnostic gap where the necessary dividend data exists.
- Store raw vendor values and adjusted values separately. Never overwrite raw observations.
- Do not combine adjusted and unadjusted Open, High, Low, and Close values in one target calculation.

### 2.4 Session definition

The target should describe the next US regular trading session, not the full extended-hours session. Use an exchange calendar and an IANA timezone (`America/New_York`), not hard-coded UTC offsets. Store source timestamps in UTC and derive session dates in US Eastern Time.

## 3. FNSPID assessment

### 3.1 Dataset profile

The original FNSPID paper and project repository describe approximately 15.7 million financial-news records and 29.7 million daily stock-price records for 4,775 companies over 1999–2023. The repository provides a stock-price archive and a news CSV through Hugging Face. A 2026 PLOS ONE article describing its FNSPID input reports daily Open, High, Low, Close, adjusted close, and Volume fields. These are potentially sufficient for the two MarketPulse target labels, subject to raw-file verification.

### 3.2 Critical timestamp limitation

A methodological audit published on 4 December 2026 reports that 99.3% of the audited US FNSPID articles have date-only timestamps. The audit also warns that a recorded publication time is not necessarily the time at which information first reached market participants. Therefore:

- FNSPID cannot be treated as a strict same-day, 8:00 PM ET point-in-time news archive for most US articles.
- Do not convert a date-only value at midnight UTC into a genuine midnight publication time.
- Do not assume all articles dated on session `t` were available at the 8:00 PM ET cutoff on `t`.
- Preserve the raw `Date` field and add explicit `timestamp_quality` and `availability_policy` fields.

### 3.3 Mandatory FNSPID classifications

Every article must be placed in one of these categories:

**A. Verified clock-time record**  
A non-placeholder clock time with a parsable timezone and a documented time convention. This is still a source-reported time, not automatically verified first availability.

**B. Date-only / placeholder-time record**  
A date with no reliable clock-time information, including timestamps normalized to `00:00:00`. These records are not eligible for same-day point-in-time use.

**C. Invalid or unresolved record**  
Missing, malformed, contradictory, or unresolvable dates; impossible time values; or records with insufficient provenance.

For predictive use of category B, run a separately named conservative-lag experiment. Do not mix it with the strict timestamped-news experiment. Determine the lag with a documented rule and test a further-session-lag sensitivity variant. The purpose is to reduce timing ambiguity, not to claim exact first availability.

### 3.4 Content-completeness audit

The Hugging Face preview exposes fields such as `Date`, `Article_title`, `Stock_symbol`, `Url`, `Publisher`, `Author`, `Article`, and extractive summary fields. The preview includes rows where article text and summary fields are null. Therefore:

- Calculate non-null coverage for title, article body, each summary, publisher, author, URL, symbol, and date.
- Report completeness by year, ticker, publisher, and timestamp class.
- Keep headline-only records separate from full-text records.
- Do not silently interpret missing article text as neutral or empty sentiment.

### 3.5 Price-data validation

The published description indicates daily OHLCV, but actual raw archive coverage must be verified. For each ticker, profile:

- Earliest/latest session date and number of sessions.
- Missing and duplicate sessions.
- Null/non-positive prices and volume.
- `high >= max(open, close)` and `low <= min(open, close)` checks.
- `high >= low` and all prices positive.
- Split and dividend adjustment behavior.
- Symbol changes and delisted tickers where identifiable.
- Calendar alignment and out-of-session observations.

Compare a sample of overlapping tickers and dates against an independent provider before relying on FNSPID prices for final labels.

### 3.6 Licensing and redistribution

The FNSPID GitHub README contains a 24 July 2025 statement saying the repository's commercial and research rights are released, but the repository's LICENSE file and Hugging Face dataset card specify Creative Commons Attribution-NonCommercial 4.0, and the README separately states that commercial use requires authorization. Treat the operative use terms as **non-commercial only unless the authors clarify otherwise in writing**.

For MarketPulse:

- Cite the dataset and paper.
- Keep source article text and raw news files out of the public Git repository.
- Do not expose FNSPID article text, summaries, or embeddings through a public API without a rights review.
- Publish code, schemas, hashes, data-quality counts, and permissible aggregate metrics rather than redistributing source records.
- Re-check the license for the exact dataset version downloaded and any underlying third-party content restrictions.

### 3.7 FNSPID verdict

**Conditional GO.** Mandatory ingestion and audit are feasible. FNSPID is useful for historical feature research and possibly conservative-lag experiments. It is not fit to serve as the sole source for strict same-session historical news features.

## 4. External data-provider comparison

### 4.1 Massive

**Best overall candidate for the unified MarketPulse provider.**

Current public individual pricing and product documentation indicate:

| Plan | Publicly listed price | Stock history window | Data mode / limits | Relevance |
|---|---:|---:|---|---|
| Stocks Basic | Free | 2 years | End-of-day; 5 API calls/minute | Smoke tests only |
| Stocks Starter | $29/month | 5 years | 15-minute delayed; unlimited calls; minute aggregates | Best first serious pilot |
| Stocks Developer | $79/month | 10 years | 15-minute delayed; unlimited calls; more historical access | Use if longer market history is justified |
| Stocks Advanced | $199/month | 20+ years | Real-time; individual non-professional users only | Not needed for an after-close MVP |

The Massive news endpoint is listed as included in Stocks plans, updated hourly, with two years of history on Basic and all available history on Starter and higher plans. The endpoint provides `published_utc` in RFC3339 UTC format, ticker associations, publisher, title, optional description, keywords, and optional sentiment insights.

Important limitations:

- The news archive begins on 22 June 2016 but is sparse until late April 2021: the provider states fewer than 500 articles before 22 April 2021.
- The provider's `insights` sentiment field begins on 2 July 2024. For older news, MarketPulse would need to run its own NLP model on available title/description text.
- The feed is updated hourly. The proposed 8:00 PM ET cutoff must be tested against actual feed update timing. Do not assume all articles published before 8:00 PM are present in the API response at exactly 8:00 PM.
- `published_utc` is a publication timestamp; the documentation does not establish that it is the first moment the article became available to MarketPulse or the market.
- Confirm storage, model-training, display, caching, and redistribution rights under the exact plan before deploying a public dashboard. Public pricing labels these plans for individual use; that should not be interpreted as automatic redistribution permission.

Why it fits:

- Daily aggregates directly support both labels.
- The same provider supports OHLC aggregates, corporate actions, ticker reference data, and timestamped news.
- The $29 Starter tier offers a reasonable five-year pilot window and does not require real-time data for the after-close forecasting use case.
- The provider offers student discounts and possible account sponsorship, but eligibility and terms should be confirmed directly; no discount is assumed in this report.

### 4.2 Tiingo

Tiingo is a useful news-timing alternative and cross-check.

Its news API provides:

- `publishedDate`: UTC datetime, usually reported by the source; if the source does not provide one, Tiingo may use the time its crawler discovered the article.
- `crawlDate`: UTC datetime recorded by Tiingo when the article was added to its database.
- Ticker tags, source, title, URL, and description.

`crawlDate` is useful because it records when Tiingo ingested an article. It is a better vendor-availability proxy than relying only on an unverified publisher timestamp, although it does not prove the exact time an individual API customer received the record.

Constraints:

- Individual Power pricing is publicly listed at $30/month.
- The non-institutional news offering provides three months of queryable history and ongoing updates, not a multi-year retrospective news archive.
- Individual plans are explicitly described as internal-use-only, and the pricing page says data may not be displayed or shared with another person or organization.
- Tiingo's older IEX feed is exchange-specific. Do not assume IEX-only volume or prices represent the full US market. Evaluate its newer consolidated feed separately if considering it for market data.

**Verdict:** useful for a private, prospective news-collection pilot and timestamp-latency study; not the preferred source for a public dashboard or five-year historical news backtest without a different license.

### 4.3 Alpaca

Alpaca offers historical market data and historical market-news endpoints. The public documentation lists historical US stock data since 2016. Its Basic data subscription is free but real-time equities coverage is IEX-only; the paid Algo Trader Plus tier is listed at $99/month and provides all-US-exchange coverage. The historical-data page also documents a 15-minute limitation on Basic versus no such limitation on the paid plan.

The historical news endpoint supports symbol and time-range queries and returns a `created_at` field. However, the public page reviewed here does not establish a sufficiently clear multi-year historical news retention window for MarketPulse.

**Verdict:** possible prototype source, but not the preferred primary price feed because Basic coverage is IEX-only and the historical-news depth needs direct verification.

### 4.4 Alpha Vantage

Alpha Vantage documents:

- A premium News & Sentiment API.
- `time_from` and `time_to` query parameters at minute precision in UTC.
- Historical and live market-news and sentiment records.
- Premium intraday OHLCV history extending 25+ years.

The documentation reviewed does not clearly establish a complete historical news-archive start date or a low-cost plan adequate for broad systematic ingestion. Premium access is required for the News & Sentiment endpoint and historical intraday endpoint.

**Verdict:** secondary candidate for a small API pilot, but not selected as the default data stack until historical retention, quota, and licensing are verified.

### 4.5 SEC EDGAR

SEC `data.sec.gov` APIs do not require API keys and submissions data is updated as filings are disseminated, with typical processing delays reported below one second. This is a valuable, high-provenance source for corporate filings and disclosures.

It is not a general financial-news feed and cannot replace FNSPID or a commercial news provider. Consider it later as a separate event-data stream for filings such as 8-K, 10-Q, and 10-K.

## 5. Recommended provider architecture

### 5.1 Recommended initial stack

| Data role | Recommended source | Usage |
|---|---|---|
| Mandatory research news | FNSPID | Historical NLP, descriptive analysis, conservative-lag experiments |
| Mandatory FNSPID prices | FNSPID | OHLCV audit and cross-provider validation; use for labels only after quality checks |
| Primary consistent market bars | Massive | Daily OHLCV and corporate actions for research and current dashboard |
| Primary timestamped historical/current news candidate | Massive | News title/description/ticker/publication timestamp; verify latency and rights |
| Optional availability-time comparator | Tiingo | Compare `crawlDate` and `publishedDate` during a private pilot |
| Optional issuer disclosures | SEC EDGAR | Timestamped filings and event features after MVP |

### 5.2 Plan selection

Start with Massive Basic (free) to test:

- Daily bars for 5–10 symbols.
- News response fields and pagination.
- Historical date filtering.
- Split/corporate-action data.
- Feed update behavior.

If tests pass, Massive Starter ($29/month, five years) is the first reasonable serious research plan to evaluate. It has 15-minute-delayed data, which is adequate for the proposed after-close daily forecasting workflow; real-time data is not a requirement for the current targets.

Do not purchase Developer or Advanced before the baseline data audit demonstrates that the longer historical window or real-time access is necessary. Ask about education/student pricing first, but treat any discount as unconfirmed until the provider confirms it.

### 5.3 Historical data stitching policy

Do not blindly concatenate FNSPID and Massive prices. First compare overlapping records by ticker/session and measure differences in OHLC values, adjustments, missing sessions, and corporate actions. Choose a primary label source for each experiment. If sources are combined, document the date boundary, adjustment methodology, and reconciliation policy. A target series must not switch providers invisibly.

## 6. Cutoff and point-in-time feasibility

### 6.1 The 8:00 PM ET cutoff is not yet approved

Massive documents hourly news updates. The provider does not promise that every article published before 8:00 PM ET will be retrievable at exactly 8:00 PM ET. Therefore the 8:00 PM ET cutoff remains a product proposal, not a validated information boundary.

### 6.2 Required operational capture

For every API poll, store:

- `provider_published_at` (for Massive, `published_utc`).
- `first_observed_at` (when MarketPulse first received that article).
- `ingested_at` (when the record was durably stored).
- `forecast_cutoff_at`.
- Provider/source identifier and response/request identifier.

For the live dashboard, only include articles actually observed by MarketPulse before the forecast snapshot. Do not backfill an article later and pretend it was present in the original forecast.

### 6.3 Historical backtest policy

For historical vendor news where only source-published timestamps exist:

- Use `published_utc` only after verifying parsing, timezone handling, and timestamp plausibility.
- Run a strict timestamp cut-off experiment.
- Run at least one conservative lag sensitivity variant.
- Explicitly describe the limitation that publisher time is not necessarily first market availability.
- Keep date-only FNSPID results in a separate experiment family.

If the research question requires exact investor first availability, the archive must provide a reliable first-seen time or the experiment cannot claim to answer that question conclusively.

## 7. Required data-feasibility pilot

Run this before any model training.

### Workstream A: FNSPID file and schema audit

1. Download the source files and record hashes, versions, sizes, and source URLs.
2. Inspect archive contents before full extraction.
3. Read the news CSV schema and a stratified sample of rows.
4. Profile timestamp classes, including `00:00:00` placeholders.
5. Measure article-body and summary completeness.
6. Profile price OHLCV fields by ticker and year.
7. Produce source-level, year-level, ticker-level, and publisher-level audit tables.
8. Keep raw source data immutable.

### Workstream B: Massive API smoke test

Using a small, diversified pilot universe:

1. Request daily aggregates across multiple months and at least one corporate-action period.
2. Check OHLC validity and session-date alignment.
3. Request historical ticker news over the same periods.
4. Measure article density by ticker and month.
5. Measure `published_utc`, title, description, publisher, tickers, and insights completeness.
6. Test pagination and rate limits.
7. Poll the news endpoint after the US close for several sessions and record first-observed times.
8. Confirm plan access and data-use rights with the provider before building a public display.

### Workstream C: Cross-provider reconciliation

Compare FNSPID and Massive prices for overlapping ticker/session pairs. Report:

- Exact match rate after documented adjustment normalization.
- Absolute and relative differences for Open, High, Low, Close, and Volume.
- Missing dates by source.
- Corporate-action mismatches.
- Suspected stale or corrected records.

### Workstream D: Data feasibility report

Produce:

- `FNSPID_AUDIT_REPORT.md`
- `MARKET_DATA_PROVIDER_COMPARISON.md`
- `NEWS_TIMESTAMP_AUDIT.md`
- `PRICE_DATA_RECONCILIATION.md`
- `DATA_SOURCE_DECISION_LOG.md`
- Machine-readable audit summaries in JSON/CSV.

## 8. Acceptance gates

Do not invent arbitrary percentage targets before observing the data. Report measured values first, then set thresholds based on the actual use case.

**Gate 1 — Target construction:** both targets can be constructed from verified regular-session OHLC data with consistent corporate-action treatment.

**Gate 2 — FNSPID:** raw file schema, timestamp classes, content completeness, price coverage, and license restrictions are documented.

**Gate 3 — Timestamped news:** a historical news source supplies usable timestamps and sufficient article coverage for the chosen test period; actual availability limitations are explicit.

**Gate 4 — Operational capture:** the application can record first-observed and ingestion timestamps and create an immutable as-of snapshot.

**Gate 5 — Licensing:** rights for storage, model training, caching, display, and public deployment are confirmed for each source.

**Gate 6 — Reconciliation:** cross-provider differences are measured and the primary price source is selected.

If a gate fails, narrow the product claim or use historical replay mode. Do not disguise a failed data gate as a model limitation.

## 9. Open decisions

1. Does the chosen Massive plan permit the exact intended dashboard display and caching pattern?
2. Does the Massive published timestamp sufficiently support the historical research cutoff, given that it is not a verified first-seen time?
3. Is a five-year price history enough, or does the experiment require ten years?
4. Can FNSPID raw OHLCV be reconciled against Massive on the overlap period?
5. Which FNSPID date-only lag rule will be frozen for the separate conservative-lag experiment?
6. Will a private Tiingo collection pilot be useful despite its limited historical query window and internal-use license?
7. Should SEC filing events be added after the main news pipeline is stable?

## 10. Go / no-go conclusion

**GO:** begin FNSPID ingestion/audit and a Massive Basic API smoke test. The target variables are supported by daily OHLC data, and there is a credible path to a unified market/news provider.

**CONDITIONAL GO:** use Massive Starter as the first paid-tier candidate only after the free pilot passes, the five-year window is accepted, and intended use rights are confirmed.

**HOLD:** do not claim that FNSPID supports strict same-day news forecasting; do not make the 8:00 PM ET cutoff a frozen requirement until hourly-feed latency is measured; do not deploy a public dashboard using third-party data until display and redistribution rights are confirmed.

---

## Sources

- FNSPID paper: https://arxiv.org/abs/2402.06698
- FNSPID repository and downloads: https://github.com/Zdong104/FNSPID_Financial_News_Dataset
- FNSPID Hugging Face dataset card: https://huggingface.co/datasets/Zihan1004/FNSPID
- 2026 FNSPID timestamp/methodological audit: https://www.mdpi.com/2504-4990/8/12/425
- 2026 PLOS ONE paper describing FNSPID OHLCV fields: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0356139
- Massive Stocks pricing: https://massive.com/stocks
- Massive Stocks API overview: https://massive.com/docs/rest/stocks/overview
- Massive ticker-news endpoint: https://massive.com/docs/rest/stocks/news
- Massive news-history coverage: https://massive.com/knowledge-base/article/how-far-back-does-massives-news-and-sentiment-data-go
- Massive student/education program: https://massive.com/education
- Tiingo news API fields: https://www.tiingo.com/documentation/news
- Tiingo pricing and licensing: https://www.tiingo.com/pricing
- Alpaca market-data plans: https://docs.alpaca.markets/us/docs/about-market-data-api
- Alpaca historical news: https://docs.alpaca.markets/us/docs/historical-news-data
- Alpha Vantage API documentation: https://www.alphavantage.co/documentation/
- SEC EDGAR APIs: https://www.sec.gov/search-filings/edgar-application-programming-interfaces
