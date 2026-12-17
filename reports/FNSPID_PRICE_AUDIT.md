# FNSPID price audit

**Audit date:** 2026-12-16 · **Snapshot:** `hf-bf9189c41527` (Hugging Face `Zihan1004/FNSPID` at revision `bf9189c41527198897d1af3e17b1a0095279fc45`) · **Status vocabulary:** PASS / FAIL / BLOCKED / NEEDS REVIEW

## Verdict

**NEEDS REVIEW.** The archive can produce both targets for most ticker-sessions after documented exclusions, but it has three structural defects that must be handled explicitly before any labels are built:

1. **Two download vintages are concatenated, with different adjustment bases.** 3,232 of 7,693 tickers (42%) stop on one of three dates in 2020. Tickers that continue past those dates switch split and dividend adjustment basis at the next session, which creates artificial overnight gaps. On 2020-07-06, 391 of 4,412 tickers show an overnight move of more than 20%, against a 0.18% median daily rate.
2. **Coverage holes in major issuers.** There are no files for META, UNH or BRK-B. GOOGL ends 2020-04-01 and FB ends 2020-07-02. (Correction 2026-12-16: NVDA *is* present as the lower-case file `nvda.csv`, 1999-01-22 to 2023-12-28; 259 archive files have lower-case names, and the original upper-case-only probe missed them.)
3. **Ticker reuse merges different issuers.** Example: `NET` holds another issuer's 1996–2018 history, a 562-day hole, then Cloudflare from 2019-09-13.

The intraday-range target is robust to the adjustment defects, because `ln(H/L)` uses same-day prices. The overnight-gap target is not, and needs the seam rule below.

## Provenance

| Item | Value |
|---|---|
| Source | `https://huggingface.co/datasets/Zihan1004/FNSPID/resolve/bf9189c4…/Stock_price/full_history.zip` |
| Size / SHA-256 | 589,525,596 bytes / `03da4fce7ebea90d5715ba3501773d410ae663b617027b338ef000a9955dab91`. Matches the HF LFS object id. |
| Manifest | [`manifests/fnspid/hf-bf9189c41527.json`](../manifests/fnspid/hf-bf9189c41527.json) |
| Archive inspection before reading | 15,388 entries: 7,693 `full_history/*.csv`, 7,694 `__MACOSX` resource forks (skipped), 0 unsafe paths. Not extracted to disk; read in memory from the zip. |
| Scripts | [`scripts/phase1/audit_fnspid_prices.py`](../scripts/phase1/audit_fnspid_prices.py), staging to `data/staged/fnspid_prices/` (gitignored) |
| Machine-readable outputs | [`reports/phase1/fnspid_price_audit_summary.json`](phase1/fnspid_price_audit_summary.json), `fnspid_price_ticker_summary.csv`, `fnspid_price_ticker_year.csv`, `fnspid_price_by_year.csv`, `fnspid_price_known_splits.csv`, `fnspid_price_dividend_probe.csv` |

## Schema

| Check | Result | Status |
|---|---|---|
| Column set | `date, volume, open, high, low, close, adj close` in every file | PASS |
| Column order | **Two orders.** 5,705 files: `date,volume,open,high,low,close,adj close`. 1,988 files: `date,open,high,low,close,adj close,volume`. Columns are mapped by name; a non-integer-volume sanity check found 0 rows. | PASS with handling (a positional reader would corrupt 26% of files) |
| Line endings | CRLF | PASS |
| Parse | 0 unparseable dates, 0 unparseable numbers, 257 rows (0.0009%) with an empty field (top: NLOK 27, BBX 22, MTA 19) | PASS |
| Row conservation | 29,677,722 rows read = 29,677,722 audited | PASS |
| Ticker identity | File name only. No company identifier, CIK or exchange field. | NEEDS REVIEW |
| Price precision | Values are float32-derived, e.g. `11.0600004196167`. Strict and tolerant (1e-6 relative) OHLC checks differ by only 2 rows. | PASS |

## Coverage

- **7,693 tickers** (the paper reports 4,775 companies), 1962-01-02 to 2023-12-28.
- **Last-date clustering** (truncation signature, not delisting):

| Last date | Tickers |
|---|---|
| 2023-12-28 | 4,429 |
| 2020-07-02 | 2,351 |
| 2020-06-19 | 425 |
| 2020-04-01 | 301 |
| Other 2020 dates | 155 |
| Other dates | 32 |

- **Active tickers by year:** 7,690 in 2020, then **4,435 in 2021**. Any 2021–2023 research sample covers at most 58% of the 2020 universe.
- **Major-issuer probe:**
  - Present through 2023: AAPL, MSFT, AMZN, TSLA, GOOG, KO, CAT, JPM, JNJ, XOM, V, AVGO, LLY, WMT, SPY, QQQ.
  - **Absent:** META, UNH, BRK-B. (NVDA is present as `nvda.csv`; see the correction above.)
  - **Truncated:** GOOGL (to 2020-04-01), FB (to 2020-07-02).
- Survivorship cannot be assessed from the data. A ticker ending in 2020 may be delisted or truncated, and the file contains no listing status. **NEEDS REVIEW**: requires an external point-in-time listing source (D-014).

## Validity checks (all rows)

| Check (D-008 PROPOSED rule) | Rows | % | Note |
|---|---:|---:|---|
| Off-calendar session (exchange_calendars XNYS) | 124 | 0.0004 | 38 dates, including 2001-09-11 to 14, 2004-06-11, 2012-10-29, 2018-12-05 (market closed) |
| Duplicate (ticker, date) | 0 | 0 | |
| `open ≤ 0` | 1,081,474 | 3.64 | 98.9% before 2000 (1980s: 828,320). H, L and C are positive in 1,081,455 of them. A missing open is encoded as 0. |
| `high/low/close ≤ 0` | 20 / 20 / 19 | ~0 | |
| `low > min(open, close)` | 1,082,998 | 3.65 | Almost entirely the `open = 0` rows |
| `high < max(open, close)` | 2,071 | 0.007 | |
| `high < low` | 113 | 0.0004 | |
| Zero volume | 1,161,626 | 3.91 | 0.7–0.8% in 2021–2023 |
| Stale repeat (identical OHLCV) | 551,795 | 1.86 | |
| `high == low` | 2,005,659 | 6.76 | Valid under D-008 (R = 0), but signals illiquidity |
| Missing XNYS sessions inside each ticker's span | 451,479 | 1.52 of expected | Not filled |
| **Row valid (D-008)** | 27,423,084 | **92.40** | 99.15–99.28% in 2021–2023, 95.1–96.0% in 2009–2013 |

Year-level validity is in [`fnspid_price_by_year.csv`](phase1/fnspid_price_by_year.csv).

## Target constructability (counts only; no target values computed, D-015)

| Target | Constructable rows | % of rows | Status |
|---|---:|---:|---|
| Intraday range `ln(H/L)` | 27,423,084 | 92.40 | PASS. Same-day ratio, independent of adjustment basis. |
| Overnight gap `|ln(O_t/C_{t−1})|`, before the seam rule | 26,905,865 | 90.66 | NEEDS REVIEW |
| Rows voided by the seam rule (D-033) | 18,232 | 0.06 | 1,385 of them move more than 5%, 504 more than 20% |
| Gap blocked by a missing previous session | 107,350 | 0.36 | Correctly excluded, never bridged |

## Corporate actions and adjustment basis

| Question | Finding | Evidence | Status |
|---|---|---|---|
| Is OHLC split-adjusted? | **Yes, within a vintage.** No jump on AAPL 2014-06-09 / 2020-08-31, TSLA 2020-08-31 / 2022-08-25, AMZN 2022-06-06. NVDA (`nvda.csv`) was not probed because of its lower-case file name; GOOGL is truncated. | `fnspid_price_known_splits.csv` | PASS (within vintage) |
| Is OHLC dividend-adjusted? | **No.** IBM's OHLC equals as-traded prices outside the seam window (see the reconciliation report). | `PRICE_DATA_RECONCILIATION.md` | PASS for D-006 |
| Is `adj close` dividend-adjusted? | **Yes.** KO and CAT show 4 adj/close ratio steps per year, matching quarterly ex-dates. Ex-dividend dates and approximate amounts are therefore inferable. | `fnspid_price_dividend_probe.csv` | PASS |
| Consistent basis across a ticker's history? | **No.** Vintage seams after 2020-04-01, 2020-06-19 and 2020-07-02. AAPL's 2020-07-06 open is 0.254 × the prior close (the 2020 4:1 split is applied only to the later vintage). GOOG and AMZN 0.05 (20:1), TSLA 0.07 (15:1 cumulative). 2,487 of 4,412 tickers have an adj-ratio break at the 2020-07-06 seam. IBM's seam is at 2020-04-02 (Kyndryl spin-off basis). | Seam analysis | **FAIL without D-033**, NEEDS REVIEW with it |
| Split-like overnight jumps | 58,306 rows in 4,187 tickers. These are candidates only: they include real events (AAPL 2000-09-29 −47%), the seams, and illiquid noise (top: RXD 797, NSSC 789). | Ticker summary | NEEDS REVIEW. Cross-check with a corporate-action feed. |
| Symbol changes and ticker reuse | Not represented. NET merges two issuers. FB is not renamed to META. | NET gap analysis | **FAIL** for identity without D-010 |
| Delistings | Not identifiable from the data | — | NEEDS REVIEW |

**PROPOSED rule D-033.** The gap target is not constructable on the first session after 2020-04-01, 2020-06-19 or 2020-07-02 for any ticker. This is implemented as `vintage_seam_expr` and tested. It is conservative: it voids at most 3 gap rows per ticker.

## Limitations

- The known-split probe uses 7 documented splits. It establishes the convention, not row-level correctness.
- No independent corporate-action feed was available. Massive is BLOCKED and Alpaca is network-blocked.
- The `row_valid` rule is the PROPOSED D-008. Changing it changes every count above.
- These counts describe the whole archive. A research universe (D-014) will select a subset.
