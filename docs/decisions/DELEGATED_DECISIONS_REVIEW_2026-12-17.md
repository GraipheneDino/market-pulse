# Review of the delegated decisions (2026-12-17)

**Scope.** The decisions made by delegation on 2026-12-16: D-000, D-014, D-015, D-017, D-034, D-040, D-041, D-043, plus the linked D-036, D-044, D-045.

**Rule for this review.** Phase 4 test results (2022–2023) already exist. A decision may not change because of how it affected those results. Every finding below rests on design reasoning or **non-test evidence** (train, validation, and pre-2022 price history). Proposed changes are **prospective**: they apply to Phase 5 onward, and the v1 results stay published and reported alongside any rerun.

**Evidence files:**

- `reports/review/d014_not_in_edgar_classification.csv`
- `reports/review/d014_v2_impact.json`
- `reports/review/d017_precision_train_windows.csv`
- `data/raw/sec/company_tickers_mf.json` (SEC fund/ETF list, retrieved 2026-12-17T06:41Z, SHA-256 `05f43641a393…`)

## Verdicts

| Decision | Verdict | One-line reason |
|---|---|---|
| D-000 PRD governs | **Keep** | No new evidence against it |
| **D-014 universe** | **Amend (v2 proposed)** | The equity filter excludes live and departed *operating companies* by current-ticker lookup. This biases the universe toward calmer stocks (§1). |
| D-015 splits | **Keep, with protocol additions** | Boundaries must not move after test results. Two structural hazards need pre-registered handling (§3). |
| **D-017 δ = 2%** | **Keep the value; add a precision rule** | 2% is a sound smallest effect of interest. Gap MAE cannot resolve 2% in a 500-session window (§2). |
| D-034 open price | **Keep** | — |
| D-040 baseline config | **Keep for Phase 4; flag one weakness** | The C4 gap ε (2.5e-6) is degenerate (§4) |
| D-041 static schedule | **Keep; add a secondary schedule in Phase 5** | Fits from 2010–2018 are 3–5 years old at test time, which favours adaptive baselines (§4) |
| D-043 GARCH omitted | **Keep** | — |
| D-044 / D-045 | **Keep, minor notes** | §4 |

## 1. D-014: the universe equity filter is defective

**What v1 does.** A ticker is eligible only if *today's* SEC `company_tickers.json` lists it as an operating company.

**What the data show.** Above some year's cut-off, 183 tickers were excluded as "not in EDGAR today". Checked against SEC's own fund list (`company_tickers_mf.json`):

- **120 are funds/ETFs.** Correctly excluded.
- **63 are not funds.** About 61 are operating companies:
  - **Ticker changed, company alive:** BK → BNY, FI → FISV, MMC → MRSH (also ANTM → ELV, CTL → LUMN, SQ → XYZ, ABC → COR, GPS → GAP).
  - **Acquired:** AGN, ALXN, ATVI, CTXS, CXO, HES, JNPR, MRO, PXD, SPLK, SWN, VMW, X, XLNX, …
  - **Bankrupt or delisted:** BBBY, JCP, RAD, ENDP, NKLA, …
  - **Residue:** TVIX and UGAZ are exchange-traded *notes* (not in the fund list); AC and SBT are unclear.

**Impact** (2010–2021 only; nothing from the test window):

| | v1 members | Wrongly excluded firms (v2-only) |
|---|---:|---:|
| Member-years | 2,400 | 242 |
| Median `ln(H/L)` | 0.0186 | **0.0237 (+27%)** |
| Median absolute gap | 0.0039 | **0.0049 (+24%)** |
| Share of gaps > 10% | 0.22% | **0.28% (+30%)** |

v2 changes **9–28 of 200 slots per year** (about 11% in 2010–2017; 9 per year in 2021–2023).

The v1 rule does not just carry a disclosed caveat. It **systematically removes riskier names** (takeover targets, distressed firms), so for a risk-forecasting product it understates exactly what is being forecast.

**Proposed v2 rule** (`mp-universe-liquid200-v2`):

- Same ranking, history, recency and plausibility rules as v1.
- The equity filter becomes a **deny-list**. A ticker is excluded if:
  - it is in SEC's fund/ETF list;
  - it is resolvable in EDGAR today as non-operating or as SIC 6221;
  - or it is on a short, documented ETN list (TVIX, UGAZ).
- Tickers unknown to EDGAR today are presumed operating companies.
- Result: 413 issues (v1: 388). No current v1 member is on the fund list.

**Residual risk.** A delisted ETN or ETF missing from both lists could slip in. The ETN list must be reviewed when the universe is rebuilt.

**Consequence.** Adopting v2 means rebuilding Phase 2–4. v1 results stay published; Phase 4 is reported for both universes, and v2 becomes primary for Phase 5+.

## 2. D-017: keep δ = 2%, but it is unmeasurable for gap MAE

**Is 2% the right *substantive* margin?** Yes.

- It sits at the scale of the improvements that matter for a risk indicator. Phase 4 shows the meaningful steps are 12–29% (baseline vs persistence), and plausible news increments are a few percent.
- A larger δ (5%) would make "news is equivalent to no news" too easy to claim.
- It was fixed before any news result exists.

**Can a 500-session test window resolve 2%?** Measured on train-period windows of 500 dates with deterministic baselines (no fitting) and the same stationary bootstrap:

| Target | Pair (correlation) | Median 95% CI half-width (relative) | Max |
|---|---|---:|---:|
| Range | mean-5 vs EWMA-5 (high) | **1.0%** | 1.6% |
| Range | median-20 vs mean-20; EWMA-20 vs EWMA-5 | 2.0% | 4.5% |
| **Gap** | mean-20 vs median-20; median-60 vs median-20 | **8.9–10.0%** | 16% |
| Events (Brier) | E0 trailing vs smoothed (high) | 0.1% | 0.15% |

A news-augmented model vs the same market model is a *highly correlated* pair, so range and events can plausibly resolve ±2%. **Gap MAE cannot.** It is dominated by rare large gaps.

**Recommendation (PROPOSED D-046):**

1. Keep δ = 2% unchanged.
2. Before the Phase 6 test unlock, the pre-registration computes, from **validation only**, the expected CI half-width for each primary comparison.
3. If it exceeds δ, equivalence is declared *unattainable* for that target, and only the difference test is reported ("better", "worse" or "inconclusive").
4. Separately, consider a **pre-registered, more precise secondary gap metric**, e.g. MAE on a winsorised or log-scale gap, or a rank/hit-rate metric. Declare it before Phase 6, never after seeing a news result.

## 3. D-015: boundaries stay; two hazards need protocol

1. **Validation contains the 2020 COVID shock.**
   - Event prevalence is 13–16% (vs about 10.6% in test).
   - Validation-best and test-best baselines differ: range EWMA-5 vs C4; gap median-20 vs median-60.
   - Selection on one shock-heavy window is fragile. **Phase 5 must add pre-registered rolling-origin folds inside train+validation** (e.g. yearly 2014–2020) and select on the fold-average, with the frozen validation set as a reported tie-breaker.
2. **The news-source break sits at the validation/calibration boundary.** Train and validation news are multi-source; calibration and test (from 2020-06-11) are nasdaq.com only. Phase 6 news-model selection on validation would therefore be tuned on a different source mix from the one it is tested on. **Phase 6 must pre-register a news-era-matched selection set**: calibration-period folds, which is also nasdaq-only, with calibration fitting then moving to a later split of that period.

## 4. Smaller findings

- **D-040, C4 gap ε.** ε = 0.5 × the smallest positive training gap = 2.5e-6, so `ln(G + ε)` is dominated by near-zero gaps (residual SD 1.65; smearing factor 2.83).
  - Phase 4 is unchanged.
  - Phase 5's linear references should **pre-declare a sensible floor**, e.g. ε = training 1st percentile of positive gaps, as a *new* model (C4b) evaluated on validation, never chosen on test.
- **D-041.** Static fits favour adaptive baselines (EWMA and medians need no fit). Phase 5 keeps static as primary for comparability and adds a pre-registered **annual expanding refit** (only target sessions before each block) applied identically to C4, E1 and the ML models.
- **D-044.** The unexplained-jump rule removes 165 target and 167 origin rows, some of them genuine crashes rather than splits. That is negligible in aggregate but sits exactly in the tail. Hand-check before any tail-risk claim.
- **D-045.** Labels exist only inside universe membership, so E0 lacks history for newly admitted issues (5,058 test rows). If v2 is rebuilt, emit history-only labels outside membership for E0.

## Decisions needed from the owner

1. **Accept D-014 v2** (and the Phase 2–4 rebuild, with both versions reported)? **Recommended: yes.**
2. **Accept D-046** (precision rule for D-017)? **Recommended: yes.**
3. Accept the Phase 5 protocol additions (rolling-origin folds, C4b, secondary expanding schedule). These are written into `docs/PHASE_5_SPECIFICATION.md` as PROPOSED.
