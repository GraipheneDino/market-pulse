# Price data reconciliation

**Date:** 2026-12-16 · **Script:** [`scripts/phase1/reconcile_prices.py`](../scripts/phase1/reconcile_prices.py) · **Outputs:** [`phase1/price_reconciliation.json`](phase1/price_reconciliation.json), [`phase1/price_reconciliation_ibm_by_year.csv`](phase1/price_reconciliation_ibm_by_year.csv)

## Status

| Pair | Status | Reason |
|---|---|---|
| FNSPID vs Massive | **BLOCKED** | No `MARKETPULSE_MASSIVE_API_KEY`. Even with a key, the Basic plan's documented 2-year window (≈2024-12 to 2026-12) **does not overlap** FNSPID (ends 2023-12-28). Overlap needs Starter (5 years) or above. |
| FNSPID vs Alpha Vantage (public `demo` key, IBM only) | **PASS for range, NEEDS REVIEW for gap** | One ticker. Demo access is limited to documented example symbols. |
| FNSPID vs Stooq | **Not performed** | Stooq returned a JavaScript proof-of-work bot challenge instead of data. Not circumvented. |
| FNSPID vs Alpaca | **BLOCKED** | `data.alpaca.markets` resolves to an ISP filter (TrustPositif) address with a mismatched TLS certificate on this network |

No price sources have been concatenated (PRD rule).

## Method

The comparison uses **adjustment-invariant log ratios**, so differing adjustment conventions do not create false mismatches:

- `ln(H/L)`: same-day, so invariant to any multiplicative adjustment. This is the range target.
- `ln(O_t / C_{t−1})`: invariant to adjustments that span both days. This is the gap target.
- `close_FNSPID / close_other`: the implied adjustment factor, which reveals conventions and seams.

Only agreement statistics are reported, never target levels (D-015).

## Result: IBM, 1999-11-01 to 2023-12-28

Alpha Vantage source: `TIME_SERIES_DAILY&symbol=IBM&outputsize=full&apikey=demo`, retrieved 2026-12-16T04:06Z, SHA-256 `18a922d9…12f0`. Metadata says as-traded daily prices, time zone `US/Eastern`.

| Measure | Result |
|---|---|
| Sessions FNSPID / AV / both | 6,079 / 6,079 / 6,079 (no missing dates on either side) |
| `ln(H/L)` abs diff ≤ 1e-4 / ≤ 1e-3 / ≤ 1e-2 | 99.77% / 99.80% / 99.98% (max 0.0133) |
| `ln(O/C_prev)` abs diff ≤ 1e-4 / ≤ 1e-3 / ≤ 1e-2 | 96.03% / 96.99% / 99.77% (14 days > 0.01) |
| Price-level factor FNSPID/AV | 1.000 throughout, **except 2020-04-02 to 2021-11-03 = 0.956** |
| Volume ratio (median) | 1.000 (1.046 inside the 0.956 window) |

Interpretation:

1. **FNSPID OHLC is as-traded except where a later corporate action was back-applied by the newer vintage.** The 0.956 window starts exactly at IBM's vintage seam (2020-04-02) and ends at the Kyndryl spin-off (2021-11-04). The newer download applied the spin-off adjustment backwards to its own rows only.
2. **The seam creates artificial gaps:**
   - 2020-04-02: FNSPID `ln(O/C_prev)` = −0.0428 vs −0.0022 as-traded.
   - Spin-off day 2021-11-04: +0.012 vs −0.033 as-traded. The real spin-off price drop is adjusted away.
3. **The open-price convention differs by era.** In 2006–2008 only 81–83% of sessions agree within 1e-3 on the gap ratio, against 96–100% in other years. Most of these differences are under 1%. The gap target depends on which "open" a source reports (official opening auction vs first trade). **NEEDS REVIEW:** the PRD and D-005 should name the open-price definition.

## What is still needed (Phase 1 exit conditions)

1. A Massive key on a plan whose history overlaps 2019–2023 (Starter or above), plus written confirmation of permitted use (see the [licensing register](LICENSING_REVIEW_REGISTER.md)). Then re-run with a pilot of at least 6 tickers, including a seam ticker (AAPL), a spin-off ticker (IBM) and a renamed ticker (META/FB).
2. Choose one primary label source per experiment. Recommended: **FNSPID for 2009–2023 Track R labels, with D-033 applied.** It covers the research era, its range ratios reconcile, and every external candidate is blocked or licence-restricted.
