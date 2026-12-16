# News timestamp audit

**Date:** 2026-12-16 · Covers FNSPID historical timestamps, external verification attempts, the date-lag argument, and operational (Massive) latency.

## Summary

| Question | Finding | Status |
|---|---|---|
| Does FNSPID carry precise publication times for ticker-tagged news? | 98.56% midnight placeholders, 0.45% round hours, 0.99% clock times | **FAIL** for strict point-in-time use |
| Is the `UTC` label reliable? | Mixed by stratum (DST test). The bulk timed stratum behaves like a **local-clock time labelled "UTC"**; Benzinga-attributed strata behave like true UTC. | **NEEDS REVIEW** (not usable as Class A) |
| Can timestamps be verified externally? | benzinga.com 12/12 and nasdaq.com 12/12 returned **HTTP 403**. Wayback earliest captures are 5.6 h to 235 days after the FNSPID times (9/12), with 3/12 uncaptured. | **BLOCKED** |
| Is the date-only lag rule safe? | Yes, for any timezone interpretation of the date (proof in §3). Not provable for dates that are *earlier* than true publication. | **CONDITIONAL** |
| Operational first-observed latency vs a 20:00 ET cutoff | Poller implemented and unit-tested; **no key, 0 sessions measured** | **BLOCKED** |
| Publication time vs first availability | FNSPID has no first-seen field. Massive `published_utc` is a publication time. Tiingo `crawlDate` is a vendor-ingestion time (documentation only). | Distinction recorded |

## 1. FNSPID timestamp classes

Classification is implemented in `marketpulse.audit.timestamps` and tested in `tests/unit/test_timestamps.py`. A date-only value is never turned into an instant.

| Class | Ticker-tagged rows | Note |
|---|---:|---|
| midnight_placeholder | 5,662,062 | Treated as date-only. 00:00 UTC equals the 20:00 EDT cutoff exactly, so treating it as a real time would place records on the inclusion boundary. |
| round_hour | 25,990 | Nasdaq 2023 rows at 16–23h, plausibly coarse times. Not precise. |
| clock_time | 56,620 | 55,976 Benzinga (mostly 2020); 644 Nasdaq |

Structure of all timed records: 99.4% have `:00` seconds, round hours are about 9× over-represented, and only 25,423 distinct times of day occur.

## 2. DST-signature test (timezone convention)

Method: compare the hour-of-day histograms of clock-time records in EDT and EST periods. Under true UTC, US-local publishing peaks shift by +1 h in EST; under a local clock mislabelled as UTC, they do not shift. Output: `reports/phase1/fnspid_news_dst_signature_by_publisher.csv`.

| Stratum | n (EDT / EST) | Best shift | Peak hour "UTC" (EDT / EST) | Reading |
|---|---|---:|---|---|
| Null publisher (bulk; reuters.com, untagged) | 9.56M / 4.96M | 0 (r = 0.984) | 09 / 08 | Local-clock-like. A peak at 08–09 equals the US pre-market **if the clock is ET**. |
| Benzinga Newsdesk | 22,290 / 7,204 | +1 (r = 0.951) | 12 / 13 | Consistent with true UTC (08:00 ET) |
| ETF Professor | 6,204 / 2,520 | +1 (r = 0.954) | 09 / 05 | True UTC (weak peak structure) |
| Paul Quintaro | 5,624 / 2,800 | +1 (r = 0.976) | 04 / 13 | True UTC |
| Lisa Levin | 15,818 / 8,994 | +1 (r = 0.697) | 08 / 07 | Inconclusive |

Conclusion: the "UTC" suffix is **not a uniform convention**. Clock times could only become Class A after per-stratum verification, which is blocked (§4). **Class A verified count = 0.**

## 3. Why the date-only lag rule is timezone-robust

Let the recorded date be *D* in some unknown timezone *Z*, with UTC offset between −12 h and +14 h. The true publication instant *P* satisfies P ≤ end of *D* in *Z* ≤ *D*+1 day 12:00 UTC, which is ≤ *D*+1 day 07:00/08:00 ET.

The rule makes the record eligible at `cutoff(next XNYS session strictly after D)`, which is ≥ (*D*+1) 20:00 ET. That is later than *P* for **every** *Z*. So the rule is safe whether the dates are UTC, ET or a crawler-local timezone.

Residual risk, not testable here: a recorded date that is **earlier** than true availability (date-of-event rather than date-of-publication), or content edited after publication. Both need the page-level verification that is blocked. Verdict: **CONDITIONAL**. Allowed as a separately labelled research family, with this limitation stated in every result.

## 4. External verification attempts

| Probe | Sample | Result | Evidence |
|---|---|---|---|
| benzinga.com page metadata | 12 clock-time records (seed 20261216) | 12 × HTTP 403 | `phase1/timestamp_verification_All_external_benzinga_com_clock_time.csv` |
| Wayback CDX earliest capture | Same 12 | 9 captured, all 339 to 339,244 minutes after FNSPID-as-UTC; 3 not captured. Cannot discriminate between hypotheses. | `phase1/timestamp_verification_wayback_benzinga.csv` |
| nasdaq.com page metadata | 12 date-only records | 12 × HTTP 403 | `phase1/timestamp_verification_nasdaq_exteral_data_nasdaq_com_midnight_placeholder.csv` |

Automated-access blocks were respected, not circumvented.

## 5. Operational news latency (Massive)

- **Endpoint documented:** `/v2/reference/news`, `published_utc` RFC3339, "Updated hourly". Reachable from this network (401 without a key).
- **Capture implementation:** `marketpulse.providers.latency` stores `provider_published_at`, `first_observed_at`, `ingested_at`, `provider_id`, `article_id`, `forecast_cutoff_at` and `poll_request_id` in an append-only JSONL. The first observation wins. Tests are in `tests/unit/test_providers.py` (6 tests pass).
- **Poller:** `scripts/phase1/news_latency_poller.py --session YYYY-MM-DD`. It polls 16:00–23:00 ET at 60 s, then re-polls the next morning. Completeness is measured as the share of articles published by the cutoff that were observed by the cutoff.
- **Measurement:** **BLOCKED.** `MARKETPULSE_MASSIVE_API_KEY` is not set; 0 sessions measured (`phase1/news_latency_status.json`). The 20:00 ET cutoff therefore remains **PROVISIONAL**. Given "updated hourly", a cutoff completeness below 100% should be expected until measured.
- **Exit evidence required:** 10 or more sessions including 1 early close, run from this network, reporting completeness and p50/p95 latency per session.

## 6. Publication time vs first availability

| Source | Field | What it is |
|---|---|---|
| FNSPID | `Date` | Source-reported (or scraper-derived) date or time; no first-seen time |
| Massive | `published_utc` | Publication time per the docs; not a first-availability time |
| Tiingo | `publishedDate` / `crawlDate` | Source-reported (or crawler) / Tiingo ingestion time |
| MarketPulse poller | `first_observed_at` | When our poller first received the record. Valid only going forward, never for history. |
