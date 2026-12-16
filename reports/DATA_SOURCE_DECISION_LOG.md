# Phase 1 data source decision log and exit gate

**Date:** 2026-12-16 · **Phase:** 1 (Data Feasibility) · **Machine-readable:** [`phase1/phase1_requirements.json`](phase1/phase1_requirements.json)

## Recommendation: **CONDITIONAL GO**, limited to historical research (Track R)

| Scope | Decision |
|---|---|
| Market-only historical research on FNSPID prices (range target; gap target with D-033 seams) | **CONDITIONAL GO.** Proceed to Phase 2 data engineering. |
| FNSPID date-only news as a separately labelled, ≥1-session-lagged research family | **CONDITIONAL GO.** Never described as point-in-time. |
| Strict point-in-time / publication-time news from FNSPID | **NO-GO** (0 verified records) |
| Operational current-data mode (Mode B), the 20:00 ET cutoff, latency | **BLOCKED** (no credentials; nothing measured) |
| Model training on Massive data | **NO-GO** without written permission (Market Data Terms §5(g)) |
| Public dashboard showing provider or article data | **NO-GO** under current licences. Narrowest honest mode: owner-only historical replay with FNSPID attribution, no article bodies. |
| Model development | **Not yet permitted.** Phase 2 and the Phase 3 dataset certification come first. |

## Gates

| Gate | Status | Measured evidence | Open risk |
|---|---|---|---|
| **G1 Target construction** | **CONDITIONAL** | Range constructable on 27,423,084 of 29,677,722 rows (92.4%; 99.15–99.28% in 2021–2023). IBM `ln(H/L)` agrees with Alpha Vantage within 1e-4 on 99.77% of 6,079 sessions. | Gap: vintage seams (D-033, 18,232 rows voided); open-price convention (D-034); regular-session extremes not verified |
| **G2 FNSPID audited** | **PASS** | Files hash-verified. Schema, classes, completeness, duplicates, mapping, price validity and licence all documented with counts. Documentation-vs-file discrepancies recorded (superset file, 8,553 symbols, 20+ hosts). | Licence conflict unresolved (documented) |
| **G3 Timestamped news** | **FAIL** (strict) / **CONDITIONAL** (lagged) | Ticker-tagged: 98.56% date-only, 0 verified clock times. "UTC" convention mixed (DST test). Publisher verification 24/24 HTTP 403. Date-lag rule is timezone-robust (proof). | Source mix changes in 2020 (nasdaq.com only from 2021); dates earlier than publication cannot be excluded |
| **G4 Operational capture** | **BLOCKED** | First-observed capture implemented and tested (6 tests). 0 sessions measured. | 20:00 ET completeness unknown with an hourly-updated feed |
| **G5 Licensing** | **FAIL** for public/commercial use and Massive training; **PASS** for non-commercial FNSPID research | FNSPID CC BY-NC 4.0 (conflicting README note). Massive individual plans: owner-only display, no redistribution, no ML training unless permitted. Tiingo internal-use only. | Written clarifications pending (Massive §5(g), FNSPID authors) |
| **G6 Reconciliation and primary source** | **CONDITIONAL** | FNSPID vs Alpha Vantage IBM done. Massive BLOCKED (and the Basic window does not overlap FNSPID). | Single-ticker evidence |

## Selected sources (PROPOSED)

| Data type | Primary | Status |
|---|---|---|
| Historical daily OHLCV (labels, features) | FNSPID `full_history.zip` (split-adjusted within vintage), with D-033 and D-036 | Selected for Track R |
| Historical news | FNSPID `nasdaq_exteral_data.csv` only (it supersets `All_external.csv`), date-lagged family | Selected, CONDITIONAL |
| Current prices and news | Massive (Basic → Starter) | BLOCKED: key, §5(g) clarification, latency test |
| Availability comparator | Tiingo `crawlDate` (private) | BLOCKED: key |
| Independent price check | Alpha Vantage (public demo, IBM) | Used; one ticker only |
| Excluded on this network | Alpaca (DNS-filtered), Stooq (bot challenge) | — |

## Required cutoff and lag changes

- **FNSPID date-only:** eligible at `cutoff(next XNYS session strictly after the recorded date)`, i.e. a lag of at least one session. Also run the pre-declared two-session sensitivity variant.
- **20:00 ET:** stays PROVISIONAL. It cannot be frozen until G4 is measured.
- **Gap target:** void the first session after each vintage seam (D-033). The open definition is pending (D-034).

## Exit evidence still needed for an unconditional GO

1. A Massive key, the smoke test (`scripts/phase1/massive_smoke_test.py`) and 10 or more latency sessions.
2. Written answers from Massive (§5(g), display) and from the FNSPID authors (licence).
3. A point-in-time listing / identity source (D-014, D-036).
4. Owner decisions: D-000, D-034, D-035.
5. Git initialised (D-001). The repository is still not under version control.

**Stop:** Phase 1 ends here. Phase 2 was not started.
