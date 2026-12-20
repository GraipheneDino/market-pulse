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

## 8. Addendum 2026-12-20: universe v2 (`mp-universe-liquid200-v2`, D-014v2)

**Decision: CONDITIONAL GO**, with the same permissions and conditions as §1 and §6, except that condition 1 (survivorship) is **reduced**. v2 is the primary universe from Phase 5 onward; the v1 outputs above remain published unchanged.

- **Config:** `configs/phase2/fnspid_canonical_v2.yaml`
- **Build:** `python -I scripts/phase2/build_canonical.py --config configs/phase2/fnspid_canonical_v2.yaml`
- **Manifest:** `reports/phase2_v2/phase2_manifest.json`
- **Outputs:** under gitignored `data/curated_v2/`

**What changed.** Only the equity filter.

- v1 *allowed* tickers that EDGAR's current list shows as operating companies.
- v2 *denies* tickers that are positively identified as non-operating:
  1. listed in SEC `company_tickers_mf.json` (28,683 fund symbols, retrieved 2026-12-17T06:41Z, SHA-256 `05f43641…`);
  2. EDGAR entity type other than operating;
  3. SIC 6221;
  4. the documented ETNs TVIX and UGAZ.
- Tickers that EDGAR no longer lists (acquired, renamed, delisted) are **kept**. This removes most of the v1 survivorship exclusion.

| Table | Rows | Logical SHA-256 (prefix) |
|---|---:|---|
| `market/bars_daily` | 1,408,705 | `f33725fdf73363fb` |
| `reference/security_ticker_history` | 413 | `1d4baf030df830f5` |
| `reference/universe_membership` | 2,800 (200 × 14 years) | `ee3dff2d7b7c48ab` |
| `news/articles` (no bodies) | 1,372,814 | `5a98355478b4c8c4` |
| `news/coverage_intervals` | 413 | `a220c58880acba6b` |

| Check | Result |
|---|---|
| Universe | 413 issues (412 tickers) over 2010–2023, against 388 in v1. Non-first segments: `BILL#4`, `NET#1`, `TWLO#1`. |
| Agreement with the pre-decision review (`reports/review/d014_v2_impact.json`) | Per-year added and dropped counts match for all 14 years. The 53 added issues are the same set. |
| Flags | 1,072 seam rows (`basis_break_before`); 898 `adjustment_verified = false`; 14,134 inferred dividend ex-dates. `source_timestamp` is null for all rows. |
| News classes | 1,369,697 `date_only_lagged`; 3,117 `unverified_research_only`. 25,343 rows have no universe segment by date. |
| Contract check `Phase3Inputs.checked` | PASS |
| Deterministic rebuild | Two consecutive builds give identical logical hashes for all five outputs. The manifest content hash also covers `code_version`, so it changes whenever `src/` changes. |
| Unit tests `tests/unit/test_phase2_canonical.py` (adds deny-list rules and "unknown to EDGAR is kept") | 10 / 10 pass |

**Conditions specific to v2:**

1. The fund list and entity types are *current* SEC files. A ticker that was a fund in the past but is reused today by an operating company, or the reverse, can be misclassified. This is the same ticker-reuse risk as §6.6.
2. Survivorship is reduced, not removed. The FNSPID file list is itself survivor-weighted, and the 2020 truncation still applies (`stale`: 94, 76 and 75 exclusions above the cut-off in 2021–2023).
