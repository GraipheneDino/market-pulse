# Phase 2 gate decision: Data Engineering (FNSPID canonical tables, Track R)

**Date:** 2026-12-16 · **Config:** `configs/phase2/fnspid_canonical_v1.yaml` (SHA-256 `760900fb…11eb`) · **Build:** `python -I scripts/phase2/build_canonical.py` · **Manifest:** `reports/phase2/phase2_manifest.json` (content SHA-256 `7de1d79f54d3be66057cf4a7b80f3dd50eb560680ea6fd0f97f83d0e21a95c1b`)

## 1. Executive decision: **CONDITIONAL GO**, historical research track (Track R) only

The canonical tables exist, satisfy the Phase 3 input contract (`Phase3Inputs.checked` passes), rebuild deterministically, and every exclusion is counted. The conditions below are known biases that must be disclosed with every downstream result. None of them is a leakage or provenance failure.

| Permitted | Not permitted |
|---|---|
| Phase 3 market-only views on this universe | Any current / live use (Mode B BLOCKED) |
| Phase 3 `date_only_lagged` news views, labelled CONDITIONAL (D-039) | Verified observed-time or publication-time news views (no qualifying source) |
| Non-commercial research (FNSPID CC BY-NC 4.0) | Public display of article content |

## 2. Inputs

- **FNSPID snapshot `hf-bf9189c41527`.** Hashes are in `manifests/fnspid/hf-bf9189c41527.json`. Only the Phase 1 staged Parquet is read (raw strings preserved).
- **SEC EDGAR cache** `data/raw/sec/entity_types.json`: 1,160 tickers.
  - 805 submissions fetched, with **0 HTTP errors**.
  - 355 tickers are absent from the current `company_tickers.json`.
  - Retrieval times are recorded per entry.

## 3. Outputs (all under gitignored `data/curated/`)

| Table | Rows | Logical SHA-256 (prefix) |
|---|---:|---|
| `market/bars_daily` | 1,342,872 | `39c0ae130410e872` |
| `reference/security_ticker_history` | 388 | `b8b1f35a3b12e27b` |
| `reference/universe_membership` | 2,800 (200 × 14 years) | `eb18a6b45194d16c` |
| `news/articles` (no bodies) | 1,314,130 | `16f5b3ccac6fb3df` |
| `news/coverage_intervals` | 388 | `f2fdb882f803cb52` |

**Coverage:**

- Bars run 2008-01-02 to 2023-12-28.
- News source dates run 2009-04-29 to 2024-01-09. Records after the last bar are never eligible for an origin in range.

## 4. Rules applied (decision references)

| Rule | Result |
|---|---|
| Rows before 2008-01-02 excluded (history only needed from 2008) | 10,332,521 of 29,677,722 staged rows |
| Ticker upper-casing (259 lower-case files, no collisions) | — |
| Issue segments on > 90-day holes (D-036) | 525 extra segments over 7,693 tickers. Three universe issues are non-first segments: `NET#1`, `TWLO#1`, `BILL#4`. |
| Universe (D-014, as amended): 200 per year by median dollar volume, ≥ 252 valid sessions, traded ≤ 10 days before the rank date, median ≤ $100B, EDGAR operating company with SIC ≠ 6221 | 388 distinct issues over 2010–2023 |
| Vintage seams → `basis_break_before` (D-033) | 1,028 rows |
| Unexplained split-like jumps → `adjustment_verified = false` (D-044) | 845 rows (range and gap both blocked) |
| Dividend ex-dates inferred from the `adj close` ratio | 13,745 rows |
| `source_timestamp` | null for all rows. Origin-bar finalisation at the cutoff is **unverifiable**. |
| News class map (D-039) | 1,311,193 `date_only_lagged`; 2,937 `unverified_research_only` (clock times) |
| News not mappable to a universe segment by date | 27,931 rows (`security_id` null, demoted in Phase 3) |
| News coverage: covered 2009-04-08 to 2023-12-28 for each issue, **for the `date_only_lagged` class only** (D-044) | **PROVISIONAL:** assumes crawl completeness. FNSPID supplies no observed-time or publication-time class. |

## 5. Universe exclusions above each year's cut-off (`reports/phase2/universe_exclusions_summary.csv`)

| Reason | Per year | Meaning |
|---|---|---|
| `not_operating_company_in_edgar` | 86–111 | ETFs and funds **and** companies absent from EDGAR's current list (acquired, renamed, delisted) |
| `stale` | 1–3 in 2014–2020; **80–97 in 2021–2023** | Files truncated in 2020 |
| `implausible_dollar_volume` | 1 per year, 2010–2014 | The index-like "FTAI" series |

## 6. Conditions (must be disclosed downstream)

1. **Survivorship bias (material).**
   - The EDGAR filter uses *current* registrations, so liquid firms that left before 2026 are excluded (ATVI, AGN, ALXN, ANTM, CTXS, HES, FB and others; list in `universe_exclusions_above_cutoff.csv`).
   - The FNSPID file list itself is also survivor-weighted.
   - Results apply to "large, liquid US operating companies that still file with the SEC", not to the full historical market.
2. **The 2020 truncation** shrinks the post-2020 candidate pool. The universe stays at 200 per year from the remaining files.
3. **Origin-bar availability is unverified** (no source timestamps).
4. **News coverage completeness is assumed.** Date-only news is CONDITIONAL (D-039). Publisher is mostly null in the nasdaq.com rows.
5. **The open-price convention** follows the label source and is unverified (D-034).
6. **Ticker-reuse risk remains.** EDGAR type is checked on the current holder of each ticker, e.g. LB maps today to a different company from FNSPID's LB history. This affects type classification only, not prices.

## 7. Verification

| Check | Result |
|---|---|
| Unit tests `tests/unit/test_phase2_canonical.py` (segments, seams, jump rule, dividend inference, universe point-in-time ranking and mutation invariance, exclusion reasons, upper-casing, news mapping and class rules, contract) | 8 / 8 pass |
| Phase 3 contract check on the real outputs | PASS |
| Deterministic rebuild | Two consecutive builds give the identical content SHA-256 `7de1d79f…5c1b` |
| Whole test suite at gate time | 175 passed |
| Target statistics computed in Phase 2 | **None.** The universe uses only dollar volume and history before each rank date. |

**Revision note (same day):** coverage rows gained a `timestamp_classes` column after the first Phase 3 real build exposed false zeros in the verified-time news views (see `docs/PHASE_3_GATE_DECISION.md` §12). The hashes above are from the rebuilt outputs.

**Next:** Phase 3 real build (done; see `docs/PHASE_3_GATE_DECISION.md`).
