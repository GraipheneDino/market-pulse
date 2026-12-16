# FNSPID news audit

**Audit date:** 2026-12-16 · **Snapshot:** `hf-bf9189c41527` (HF `Zihan1004/FNSPID` at `bf9189c41527198897d1af3e17b1a0095279fc45`) · **Prices:** see [FNSPID_PRICE_AUDIT.md](FNSPID_PRICE_AUDIT.md) · **Timestamps:** see [NEWS_TIMESTAMP_AUDIT.md](NEWS_TIMESTAMP_AUDIT.md)

## Verdict

| Use | Status |
|---|---|
| Ingestion, provenance, schema, completeness, duplicates, mapping documented | **PASS** |
| Strict point-in-time (same-session) news features | **FAIL**: 0 records with verified clock times; 98.6% of ticker-tagged records are date-only |
| Separately labelled date-lagged research family (lag ≥ 1 session) | **CONDITIONAL**: lag robust to any timezone interpretation; date accuracy unverifiable (publisher pages return 403) |
| Commercial use, public redistribution of text | **FAIL / UNRESOLVED**: licence conflict (see the licensing register) |

## 1. Provenance

| File | Bytes | SHA-256 (matches HF LFS oid) | Rows parsed | Parser rejects |
|---|---:|---|---:|---:|
| `Stock_news/All_external.csv` | 5,731,397,037 | `5d4c0180…5c3` | 13,057,514 | 0 |
| `Stock_news/nasdaq_exteral_data.csv` | 23,232,979,597 | `1a7a3eb8…4da` | 15,549,299 | 0 |

- Manifest: [`manifests/fnspid/hf-bf9189c41527.json`](../manifests/fnspid/hf-bf9189c41527.json). Raw files are read-only.
- Staging: [`scripts/phase1/stage_fnspid_news.py`](../scripts/phase1/stage_fnspid_news.py) (streamed pyarrow, all strings, `null_values=[""]` only). No article text is stored outside the raw files.
- Audit: [`scripts/phase1/audit_fnspid_news.py`](../scripts/phase1/audit_fnspid_news.py). Machine-readable outputs are `reports/phase1/fnspid_news_*.csv` and `fnspid_news_audit_summary.json`.
- The rebuild is deterministic (`reports/phase1/pipeline_determinism.json`).

## 2. Documentation vs observed files (mandatory comparison)

| Claim (paper / README / card) | Observed | Match |
|---|---|---|
| "15.7 million … news records" | `nasdaq_exteral_data.csv` = 15,549,299 rows. **It contains every one of `All_external.csv`'s 13,057,514 rows** (exact 5-field anti-join) plus 2,491,785 nasdaq.com rows. | ≈ for the nasdaq file. **The two files must never be combined** (that would double-count 13.06M records). |
| 1999–2023 | Source dates 1914-09-16 to 2024-01-09 (6 rows before 1999, 70 after 2023) | Mostly |
| "4,775 S&P500 companies" | 8,553 distinct symbols in news; 7,693 price files | No |
| Columns per the HF viewer | As listed, **plus `Unnamed: 0`** (a pandas index) in the nasdaq file | Partial |
| "four stock market news websites" | 20+ hosts. Ticker-tagged: nasdaq.com, benzinga.com, seekingalpha.com, zacks.com, gurufocus.com, investors.com and others. Untagged: reuters.com (8.56M), lenta.ru (0.80M, Russian-language), bloomberg.com (0.45M) | No |
| Extractive summaries | 100% null in `All_external`; null in the shared 13.06M rows of the nasdaq file | Mostly absent |
| Time-aligned news | 98.6% of ticker-tagged records are date-only (§4) | No |

## 3. Schema and completeness (nasdaq file = the distinct record set)

| Field | Null rows | % null |
|---|---:|---:|
| Date | 0 | 0 |
| Article_title | 1 | 0.0 |
| **Stock_symbol** | **9,804,627** | **63.1** (reuters, lenta.ru, bloomberg: untagged general news) |
| Url | 686 | 0.0 |
| Publisher | 11,522,656 | 74.1 |
| Author | 14,362,984 | 92.4 |
| **Article body** | 11,809,209 | 75.9 (bodies: 3.74M rows) |
| Lsa / Luhn / Textrank / Lexrank summaries | 13,057,521–522 | 84.0 |

Content completeness for **ticker-tagged records** (5,744,672):

- **Body present only for nasdaq.com rows** (2,491,778 of 2,491,785). Benzinga, Seeking Alpha, Zacks, GuruFocus and investors.com rows are headline-only.
- In `All_external`, rows with bodies have no symbol.

Full tables are in `fnspid_news_coverage_completeness_by_year.csv`, `fnspid_news_publisher_coverage.csv` and `fnspid_news_completeness_by_ts_class.csv`.

## 4. Timestamp classes (details in NEWS_TIMESTAMP_AUDIT.md)

| Class (raw `Date`) | All records (nasdaq file) | Ticker-tagged |
|---|---:|---:|
| `midnight_placeholder` (`00:00:00 UTC`, treated as date-only) | 6,921,028 (44.5%) | 5,662,062 (**98.56%**) |
| `round_hour` (HH:00:00) | 1,309,383 (8.4%) | 25,990 (0.45%) |
| `clock_time` | 7,318,888 (47.1%) | 56,620 (0.99%) |
| `malformed` / `missing` | 0 | 0 |

Additional structure:

- 99.4% of timed records have seconds = 00 (minute precision).
- Only 25,423 distinct times of day appear.
- Ticker-tagged clock times are almost all Benzinga (55,976), mostly 2020.

## 5. Coverage over time (ticker-tagged, symbol has a price file, date within the price span)

4,532,792 of 5,744,672 ticker-tagged rows (78.9%) map to a price file covering their date.

| Year | Rows | Ticker-days | Tickers | With body |
|---|---:|---:|---:|---:|
| 2009 | 8,635 | 5,805 | 1,396 | 732 |
| 2012 | 173,081 | 96,797 | 3,069 | 31,985 |
| 2015 | 364,444 | 195,509 | 4,136 | 99,938 |
| 2018 | 547,059 | 279,577 | 4,884 | 165,362 |
| 2019 | 563,352 | 289,088 | 5,158 | 114,304 |
| 2020 | 319,823 | 166,237 | 5,097 | 137,456 |
| 2021 | 160,657 | 101,730 | 3,452 | 160,657 |
| 2022 | 246,572 | 143,306 | 3,453 | 246,567 |
| 2023 | 785,913 | 165,265 | 3,832 | 785,911 |

All years are in [`fnspid_news_ticker_tagged_by_year.csv`](phase1/fnspid_news_ticker_tagged_by_year.csv).

**Source-composition break:** every non-Nasdaq ticker-tagged source ends by 2020-06-11. **2021–2023 news is nasdaq.com only.** The frozen test window (2022–2023) therefore has a different news-source mix from any pre-2020 training data. Any comparison across that boundary confounds source change with market change.

## 6. Duplicates (nasdaq file)

| Key | Duplicate groups | Rows in duplicate groups |
|---|---:|---:|
| Exact record (date, title, symbol, url, publisher) | 15,203 | 33,830 |
| URL + symbol | 24,536 | 212,516 |
| Normalised title + symbol + date | 756,418 | 2,321,702 |
| URL across symbols (multi-ticker articles) | 917,866 | 3,880,327 |
| Normalised title, any symbol | 1,603,085 | 7,587,053 (boilerplate such as "Stocks That Hit 52-Week Highs…") |

- Symbols per URL range up to 1,704 (`fnspid_news_symbols_per_url.csv`). Articles must not be spread equally across all tagged tickers (spec §8.5).
- Near-duplicate estimate (2020 sample, 5,706 titles, word-bigram Jaccard ≥ 0.8, threshold **not validated**, D-030): 14.9% of titles fall in a near-duplicate pair, mostly exact after normalisation (4,617 of 4,737 pairs).

## 7. Ticker mapping

| Check (nasdaq file) | Count |
|---|---:|
| Ticker-tagged rows | 5,744,672 |
| Symbol format valid (`^[A-Z][A-Z0-9.\-]{0,9}$`) | 5,744,672 |
| Symbol has a price file | 4,699,756 (81.8%) |
| Date within that file's price span | 4,532,792 (78.9%) |
| Body mentions the symbol as a token (multi-char symbols, rows with body) | 1,709,618 of 2,452,015 (69.7%) |
| Title mentions the symbol (multi-char) | 917,578 of 5,678,481 (16.2%) |

- The top unmapped symbols are in `fnspid_news_symbols_without_price_file_top50.csv`.
- **Ticker-reuse risk:** mapping is by symbol only. Price files are not issuer-keyed (see the price audit, e.g. NET). Mapping confidence is unknown.

## 8. PRD classification (rules v0, PROPOSED)

| Class | Rows (nasdaq file) | Rule |
|---|---:|---|
| A: verified point-in-time | **0** verified. 36,406 *candidates* (clock time, mapped) | Timezone convention unverified; external verification blocked |
| B: date-level / lagged | 4,663,350 | Mapped, date parseable, placeholder or round-hour time |
| C: unresolved / research-only | 10,849,543 | No symbol, symbol without price coverage, or date out of range |

## 9. Limitations

- Content drift (post-publication edits to bodies) could not be assessed: both publisher sites return 403 to automated requests.
- The near-duplicate threshold is unvalidated.
- Mapping quality was not hand-checked.
