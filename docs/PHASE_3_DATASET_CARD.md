# Phase 3 dataset card

**Status (2026-12-16):** built on real data. Dataset `mp-dataset-v1-track-r`, lineage content `959966b9…`, 697,107 samples over 388 issues, 2010–2023. Market-only views and the FNSPID date-lagged news view are **CONDITIONAL GO**; the verified observed-time and publication-time views are empty (no qualifying source). Counts, label statistics (outside the test window), exclusions and limitations are in [PHASE_3_GATE_DECISION.md](PHASE_3_GATE_DECISION.md). The design description below still applies.

## Contents (per family: `range_continuous`, `gap_continuous`, `range_event`, `gap_event`)

| View | Features | Real data status |
|---|---|---|
| `market_only` | 62 market features ([dictionary §4](PHASE_3_DATA_DICTIONARY.md)) | BLOCKED: Phase 2 |
| `news_only/verified_observed_time` | 14 activity features | BLOCKED: no approved source with historical first-observed times |
| `news_only/verified_publication_time_proxy` | 14 | BLOCKED: no approved source (FNSPID clock-time convention unverified; Massive licence D-035) |
| `news_only/date_only_lagged` | 14 | BLOCKED: Phase 2. Eligibility also depends on the Phase 1 date-semantics verdict. |
| `market_news/<variant>` | 62 + 14 | as above |

Each news view uses the intersection sample listed in `reports/common_sample_manifest.csv`. The broader `market_only` sample is kept so the cost of news coverage can be measured.

## Composition rules

- **Price basis:** split-adjusted, not dividend-adjusted. Rows whose adjustment basis Phase 2 cannot verify are BLOCKED (`adjustment_unverified`). Adjustment-basis breaks (FNSPID vintage seams, D-033) void the gap target.
- **Exclusions** are explicit and reason-coded ([dictionary §6](PHASE_3_DATA_DICTIONARY.md)). Extreme but valid observations are kept.
- **Splits (D-015, FINAL):** train 2010-01-04 to 2018-12-28, validation 2019-01-02 to 2020-06-29, calibration 2020-07-01 to 2021-12-30, test 2022-01-03 to 2023-12-28, with a one-session embargo. Label statistics are produced only outside the test window.
- **Not included:** sentiment and embeddings (D-023), benchmark and sector context (D-026).

## Known biases and limitations (inherited from Phase 1 evidence)

- FNSPID prices: 42% of tickers truncated in 2020, META/UNH/BRK-B absent (NVDA present as `nvda.csv`), ticker reuse (NET), open-price convention differences 2006–2008. See `reports/FNSPID_PRICE_AUDIT.md`.
- Survivorship bias: the universe (D-014) uses the FNSPID file list and the current SEC EDGAR equity classification, so firms that left before 2026 are excluded.
- Origin-bar availability at the cutoff is unverifiable for FNSPID.

## Test evidence (synthetic fixture build, not market data)

`mp3.py build --fixture`: 1,029 samples over 3 synthetic securities. `market_only` rows: range 1,017, gap 1,016, range event 412, gap event 409. News views: 498 (continuous) and 182–183 (event) per variant. Content hash `78011c8dac6b…` reproduces exactly on rebuild. These numbers describe the fixture and carry no information about real markets.
