# 04 · Data feasibility plan

**Status:** PROPOSED (2026-12-16). FNSPID is a mandatory dataset (PRD §6.1 **REQ**). No FNSPID feature may enter a forecasting experiment until the audit in Part A has finished and its classifications are frozen.

---

## Part A · FNSPID audit methodology

### A.1 What is known today

| Claim | Source (accessed 2026-12-16) | Status |
|---|---|---|
| 15.7M news records, 29.7M price records, 4,775 "S&P500 companies", 1999–2023 | GitHub README; arXiv abstract | Stated by the authors. Not yet VERIFIED by us. |
| Files `Stock_news/nasdaq_exteral_data.csv` and `Stock_price/full_history.zip`, about 29.6 GB in total | GitHub README; HF card | Stated |
| News columns `Date, Article_title, Stock_symbol, Url, Publisher, Author, Article, Lsa_summary, Luhn_summary, Textrank_summary, Lexrank_summary` | HF viewer schema (partial; the viewer errored) | Partially observed |
| `Date` samples `"2020-06-05 06:30:54 UTC"`, `"2020-05-22 00:00:00 UTC"` | HF viewer | Observed in preview |
| Licence: CC BY-NC 4.0 (HF card) vs "rights released" (GitHub note dated 2025-07-24) vs a commercial-use prohibition (GitHub disclaimer) | HF; GitHub | **Conflicting** |
| Price columns and adjustment basis | — | Unknown |

### A.2 Audit preconditions

1. Git is initialised (D-001), and the audit code is versioned before it runs.
2. Download into its own empty directory under `data/raw/fnspid/<snapshot_id>/`. Record SHA-256 per file in `manifests/`.
3. **Test-period protection.** Before computing **any** distribution of range, gap or returns, freeze the candidate test boundary (D-015). The audit may count records, coverage and timestamps in every period. It must not compute target statistics or feature-target relationships inside the reserved test period.

### A.3 Audit checks (PRD §6.3 **REQ**)

Every check reports a count, a percentage of the relevant denominator, and a breakdown by year and by publisher.

| # | Check | Method | Output |
|---|---|---|---|
| N1 | Raw timestamp format | Regex families over `raw_date`. Parse success rate. | Format inventory with counts |
| N2 | Date-only vs time-specific | Share of `00:00:00` time parts. Compare with the expected share if times were uniform (1/86,400). | Placeholder-midnight rate by publisher and year |
| N3 | Timezone consistency | **DST-signature test** (A.4) | Inferred effective timezone per publisher |
| N4 | Missing timestamps | Null or unparseable | Count |
| N5 | Exact duplicates | Hash of normalised `(headline, url)`, then `(headline, symbol, date)` | Duplicate groups |
| N6 | Near duplicates | MinHash over headline shingles on a sample; threshold calibrated on hand labels (D-030) | Estimated near-duplicate rate with CI |
| N7 | Publisher coverage | Counts by publisher × year | Coverage matrix |
| N8 | Ticker mapping quality | Symbol present in the price files for that date? Symbol reused by another issuer? Headline mentions company name or ticker on a stratified sample of at least 400? | Mapping error rate with CI |
| N9 | Missing article text | Null or empty `Article` | Rate by publisher and year |
| N10 | Timestamp anomalies | Future-dated (after 2023 scrape window), before 1999, before the company's first price row, clustered identical times | Counts |
| N11 | Session alignment | Map `parsed_ts_utc` to an XNYS origin under each timezone hypothesis | Share of records whose assigned origin differs between hypotheses (sensitivity) |
| N12 | Content drift | Sample of at least 200 URLs: compare `Article` text with an archived capture near publication (Wayback Machine, if available and permitted) | Rate of material post-publication edits (or "not assessable") |
| N13 | Documentation vs files | The column list, counts and date range claimed in the paper and README against what is observed | Discrepancy table (**mandatory**) |
| P1 | OHLC validity | `L ≤ min(O,C) ≤ max(O,C) ≤ H`, `L > 0`, volume ≥ 0 | Invalid rows |
| P2 | Calendar alignment | Rows on non-XNYS days; XNYS sessions missing per issue | Counts |
| P3 | Adjustment detection | Close-to-open ratios near common split factors (2, 3, 1.5, 0.5, 1/3, …) on candidate dates. Cross-check against an independent split source on a sample. If an `Adj Close` column exists, compare `Adj Close / Close` over time. | Inferred adjustment basis (split-adjusted? dividend-adjusted?) |
| P4 | Stale bars | Identical OHLCV on consecutive sessions | Count |
| P5 | Coverage | First and last date per issue; share of delisted issues (last date well before 2023-12) | Survivorship indicators |
| P6 | Regular-session extremes | Compare H/L with an independent source that documents its session definition on a sample (if one is obtainable) | "Verified", "inconsistent" or "not assessable" |

### A.4 DST-signature test for the timezone hypothesis (N3)

News volume has strong local-time peaks, such as pre-market and the post-close earnings releases.

- If `Date` really is UTC, the local-ET peak hours appear in UTC **shifted by one hour** between EDT and EST periods.
- If `Date` is ET mislabelled as UTC, the peak hours are **identical** across DST periods.

Method:

1. Compare the hour-of-day histograms for the 4 weeks before and after each DST transition. Exclude midnight placeholders.
2. Estimate the shift that maximises cross-correlation.
3. Report the result per publisher.

This is cheap and needs no external data. Treat it as evidence, not proof. It is corroborated by the URL sample in A.5.

### A.5 Classification rules (PRD §6.2 **REQ**; rules PROPOSED, D-012)

The unit of validation is a **publisher × period stratum**. Validating 15.7M rows individually is infeasible.

**Class A: Verified point-in-time.** A record qualifies only if every condition holds:

1. Its time part is not a placeholder (not `00:00:00`, not a clustered constant).
2. Its stratum passed the timezone test (A.4).
3. Its stratum passed sample verification. For a random sample of at least 100 records per stratum, compare the dataset time with an independent time: the publisher page's machine-readable publication time, or an archive capture whose time bounds publication from above. The stratum passes if the one-sided 95% upper bound on the "dataset time earlier than the independent bound by more than 15 minutes" rate is ≤ 2%. The 100-record sample size, 15-minute tolerance and 2% bound are PROPOSED values to fix in D-012.

`available_at_utc = parsed_ts_utc + safety_buffer`, with the buffer equal to the 99th percentile of observed lag in the stratum sample, rounded up to 5 minutes. PROPOSED.

**Class B: Date-level / lagged research.** The record has a parseable date but fails Class A only because its time is missing or unverified.

`available_at_utc` = the end of calendar date *D* in America/New_York (`D 23:59:59.999999 ET`). Because ET is behind UTC, this is the latest plausible instant whether *D* is a UTC or an ET date. The record is therefore first used at the first origin whose cutoff is after that instant. In practice that is the close of the next trading session after *D*, a lag of at least one session (D-013). The A.3 N11 result decides whether this bound is sufficient. If dates themselves look shifted by a day, the lag increases.

**Class C: Research-only / unverified.** Unparseable or missing date, failed mapping (N8), timestamp anomalies (N10), or a stratum that failed both the A.4 and the A.5 checks. Used for descriptive audit only.

**Movement rule.** A record changes class only through a new `timestamp_rules` version plus a decision-log entry (PRD §6.2 **REQ**).

### A.6 Audit report and exit criteria

`reports/audits/fnspid/AUDIT_<snapshot>.md` contains:

- Every check from A.3 with counts and percentages.
- Class A, B and C counts and percentages, overall and per year and publisher.
- The documentation-vs-observed table.
- The adjustment-basis finding.
- The licence finding.
- **Power inputs:** the number of `(issue, origin)` pairs with at least one Class A article, and the same for Class B, per candidate partition. These are counts only, with no targets.

The audit exits when:

- Every check reports.
- The classification rules are frozen, with a hash recorded.
- The owner records a fallback-ladder decision (Part E).

---

## Part B · Operational (current) provider evaluation

FNSPID cannot power a current dashboard because it ends in 2023 (PRD §6.1 **REQ**). **No provider capability is assumed here.** Every row below is to be measured.

### B.1 Requirements

| # | Requirement | Measurement |
|---|---|---|
| P-1 | Daily OHLCV for US equities, regular-session high and low documented | Docs plus sample comparison |
| P-2 | Finalised bar for session *t* available before the cutoff (20:00 ET, PROVISIONAL) | Poll timestamps over at least 10 sessions, including an early close |
| P-3 | Corporate actions (splits, dividends) with announcement or effective dates | Sample of known events |
| P-4 | Historical depth of at least 2 years of daily bars, so the 252-session threshold plus features can initialise | Request |
| P-5 | News with publication timestamps (second precision, stated timezone) and ticker tags | Sample; compare with our `first_seen_at_utc` |
| P-6 | Access from the owner's environment (Indonesia per the Project Guide), data-only (no brokerage), cost within budget | Probe from that environment |
| P-7 | Licence permits storage, model training, derived features and **display** of headlines and links in a deployed app | Terms review |
| P-8 | Rate limits are sufficient for universe size × daily polling | Docs plus measurement |
| P-9 | Revision behaviour: are bars or news edited after first delivery? | Re-poll after 24 h, compare hashes |

### B.2 Candidates

Listing a candidate here is not a claim about its capabilities.

- **Market:** candidates for evaluation include Alpaca (already probed in Phase 0, with no response from a credential-free request), Tiingo, Polygon-family APIs, EODHD and Nasdaq Data Link offerings. The NYSE Daily TAQ sample is for reconciliation only (typically available 20:30 ET, after the cutoff).
- **News:** candidates for evaluation include Finnhub, Tiingo News, Alpaca News, and **SEC EDGAR filings**. EDGAR is a public text source with filer acceptance times, which could give genuinely point-in-time event text (8-K). Its timestamp semantics must still be verified.

### B.3 Probe protocol

1. Register at the free or lowest tier.
2. Run the probe **from the intended runtime environment**.
3. Store the raw responses as snapshots with manifests.
4. Score P-1 to P-9 as pass, fail or unknown, with evidence links.
5. Record the result in D-022.
6. If no provider passes P-2, P-5 and P-7, the deployment gate keeps the app in historical replay or demo mode (PRD §14.3 **REQ**).

---

## Part C · Supplementary historical data needed for Track R

| Need | Why | Status |
|---|---|---|
| Benchmark series (e.g. a broad index ETF) with OHLC | Market-context features (PRD §7.1) | UNRESOLVED (D-026). Check whether FNSPID's price files include it. |
| Point-in-time sector classification | Sector context | UNRESOLVED. Drop the feature group if no point-in-time source is available, and document the decision. |
| Historical index membership with dates | Research universe without survivorship bias (PRD §6.6) | UNRESOLVED (D-014) |
| Split and dividend history | Adjustment and ex-date flags | Possibly derivable from P3 plus a provider |

---

## Part D · Licensing assessment

- **FNSPID:** treat it as CC BY-NC 4.0, the most restrictive stated licence (PROPOSED, D-025). Usage is limited to non-commercial research. Attribute the dataset in the app and reports. Article text belongs to its publishers: **never display or redistribute bodies**. Show the headline, publisher, timestamp and link only. Write to the authors only if a commercial use is ever contemplated.
- **Providers:** run the P-7 terms review per provider and record the clauses in `configs/sources/<id>.yaml` (`licence_ref`, `display_allowed`, `retention_days`).

---

## Part E · Fallback ladder (resolves C-08)

The owner chooses one rung, **after** the audit counts and **before** any news model is fitted.

| Rung | Condition (from audit counts, no targets) | Primary news experiment | Claim language |
|---|---|---|---|
| E1 | Class A pairs are sufficient in train, calibration and test (the sufficiency threshold is pre-declared in D-016 from a power calculation) | Class A only | "Strict point-in-time" |
| E2 | Class A is insufficient, Class B is sufficient | Class B with ≥1-session lag | "Conservatively lagged, date-level news". Never described as precisely timestamped. |
| E3 | Both insufficient | Market-only research. News analysis descriptive only. | "News value not testable with FNSPID under the PIT standard". This is a documented negative feasibility result. |

Each rung's alternative stays available as a labelled secondary analysis.
