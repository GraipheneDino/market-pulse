# Market and news data provider comparison

**Date:** 2026-12-16. **Network evidence** was gathered from the owner's workstation by [`scripts/phase1/provider_reachability.py`](../scripts/phase1/provider_reachability.py), output in [`phase1/provider_reachability.json`](phase1/provider_reachability.json). **Documentation evidence** comes from official pages read on 2026-12-16. Nothing below assumes a capability that was not either measured or read on the provider's own page.

## 1. Measured reachability from this network (no credentials sent)

| Endpoint | DNS / TLS | HTTP result | Status |
|---|---|---|---|
| `api.massive.com` aggregates and news | Resolves, TLS valid (SAN `api.massive.com`) | 401 `"API Key was not provided"` | Reachable. **Smoke test BLOCKED: no key.** |
| `api.polygon.io` (legacy host) | TLS valid | 401 (same body) | Reachable |
| `api.tiingo.com` news | TLS valid | 403 `"Please supply a token"` | Reachable. BLOCKED: no key. |
| `data.alpaca.markets` and `docs.alpaca.markets` | **Resolve to 103.123.248.32 with a certificate for `trustpositif.moratelindo.io`** | TLS failure | **FAIL: blocked by the national DNS filter on this network** |
| `www.alphavantage.co` NEWS_SENTIMENT (public `demo` key) | TLS valid | 200, `feed` items | Reachable. `time_published` like `20261215T205300` **has no timezone designator**. |
| `data.sec.gov` submissions | TLS valid | 200 | Reachable |
| Stooq CSV | — | 200, but a JavaScript proof-of-work bot challenge, not data | Not usable (not circumvented) |

Alpaca would require a VPN or a different network. Whether that is permitted by Alpaca's terms or by local law was not assessed. **NEEDS REVIEW** before considering Alpaca.

## 2. Documentation comparison

| Criterion | Massive | Tiingo | Alpaca | Alpha Vantage |
|---|---|---|---|---|
| Daily OHLCV | `/v2/aggs/ticker/{t}/range/1/day/…`. `adjusted` default not stated on the overview page. | Yes (not tested) | Docs unreachable | `TIME_SERIES_DAILY` (as-traded; demo verified). `…_ADJUSTED` is **premium**. |
| Corporate actions | `/stocks/v1/splits`, `/stocks/v1/dividends`. Ticker events `/vX/…/events` is experimental. | Not reviewed | Docs unreachable | Not reviewed |
| News endpoint | `/v2/reference/news`; `published_utc` RFC3339 UTC; tickers, publisher, title, description, keywords, insights; `limit` ≤ 1000; cursor pagination | `publishedDate` (source-reported, or crawler discovery if absent) **and `crawlDate`** (Tiingo ingestion time) | Docs unreachable | NEWS_SENTIMENT is **premium**. `time_from` uses YYYYMMDDTHHMM. Response timezone not stated. |
| News update cadence | "Updated hourly" (all plans) | Not stated | — | Not stated |
| News history | From 2016-06-22, but **fewer than 500 articles before 2021-04-22** (fewer than 50 a year in 2016–2019, about 200 in 2020). Basic: 2 years; Starter and above: all. | "3 Months of queryable history" on individual plans | — | Not stated |
| Sentiment field | `insights` only from 2024-07-02 17:46 UTC | None | — | Included (premium) |
| Price / plan | Basic $0 (2 years history, end-of-day, 5 calls/min). Starter $29 (5 years, 15-min delayed). Developer $79 (10 years). Advanced $199. Business $2,499. | Starter $0, Power $30/mo, business $50/mo for internal commercial use | — | Free key, premium tiers |
| Licence headline | Individual plans: "personal, non-commercial, non-business". **ML training prohibited unless expressly permitted (Market Data Terms §5(g)).** Display to anyone else requires Business. | "Internal Use Only": "you may not display or share the data with another person or organization" | — | Personal, non-commercial unless agreed in writing |
| Reachable here | Yes | Yes | **No** | Yes |

Sources (accessed 2026-12-16):

- [Massive news docs](https://massive.com/docs/rest/stocks/news)
- [Massive stocks overview](https://massive.com/docs/rest/stocks/overview)
- [Massive pricing](https://massive.com/stocks)
- [Massive news history KB](https://massive.com/knowledge-base/article/how-far-back-does-massives-news-and-sentiment-data-go)
- [Massive Market Data Terms](https://massive.com/legal/market-data-terms-of-service)
- [Massive Individuals ToS](https://massive.com/legal/individuals-terms-of-service)
- [Massive display KB](https://massive.com/knowledge-base/article/which-plan-do-i-need-to-show-massive-data-in-my-app)
- [Tiingo news docs](https://www.tiingo.com/documentation/news)
- [Tiingo pricing](https://www.tiingo.com/about/pricing)
- [Alpha Vantage docs](https://www.alphavantage.co/documentation/)
- [Alpha Vantage terms](https://alphavantage.co/terms_of_service) (via search result summary only)

## 3. Corrections to the feasibility assessment (v1.0)

| Assessment claim | Finding | Effect |
|---|---|---|
| Massive is the "strongest candidate for a unified external source" for model research | Massive's Market Data Terms §5(g) bar using Information "to train, fine-tune or distill an artificial-intelligence or machine-learning model" unless expressly permitted | **Massive cannot be the training-data source without written permission.** Its role narrows to a private, operational, display-to-self feed, pending clarification. |
| Starter is "the best first serious pilot" with 5 years of history | 5 years of news history is mostly empty before 2021-04-22. Price history overlaps FNSPID only from about 2021-12 onward. | Starter gives about 2 years of FNSPID price overlap and no meaningful pre-2021 news |
| Alpaca is a possible prototype source | Not reachable from this network | Excluded unless network access is resolved |
| "99.3% of audited US FNSPID articles are date-only" | The MDPI paper states this for its U.S. replication sample (seven banks, 2018–2020), not the whole dataset | Our own full-file measurement replaces it (see the [FNSPID audit](FNSPID_AUDIT_REPORT.md)) |

## 4. Recommendation (PROPOSED)

| Role | Source | Status |
|---|---|---|
| Historical labels (Track R) | FNSPID prices with D-033 | NEEDS REVIEW (seams, identity) |
| Historical news (Track R) | FNSPID, date-level/lagged family only | See the news audit |
| Operational prices and news (Mode B, private, single user) | Massive Basic, then Starter, **only after** a written answer on §5(g) and a passing smoke test | BLOCKED |
| Availability-time comparator (private) | Tiingo `crawlDate` | BLOCKED (no key). Internal use only. |
| Filings (later) | SEC EDGAR | Reachable. Not evaluated further in Phase 1. |
| Public dashboard data | **None qualifies** under individual licences | FAIL. Requires business or redistribution licences. |
