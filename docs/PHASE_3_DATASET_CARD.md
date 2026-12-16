# Phase 3 dataset card

**Status:** **No real forecasting dataset has been built.** Phase 2 canonical inputs do not exist, so every real dataset view is **BLOCKED**. This card documents the dataset *design*, as implemented and tested, and will be completed when a Phase 2-certified snapshot is processed.

| Item | Value |
|---|---|
| Dataset family | `mp-dataset-v1` |
| Target contract | `configs/targets/target_contract_v1.yaml` (`mp-target-contract-v1`) |
| Builder | `src/marketpulse/datasets/pipeline.py` via `scripts/phase3/mp3.py build` |
| Unit of observation | One security at one forecast origin (`sample_id`) |
| Horizon | Next XNYS regular session |
| Cutoff | 20:00 America/New_York, inclusive. **PROVISIONAL** (D-003; source finalization unmeasured) |
| Intended use | Phase 4+ research on next-session range and gap risk. Not trading advice. |
| Not intended for | Claims of news value (not yet tested); live forecasting (Mode B BLOCKED) |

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
- **Splits:** the test window (target sessions 2022-01-03 to 2023-12-28) is ACCEPTED. Train, validation and calibration are UNFROZEN. Label statistics are produced only outside the test window.
- **Not included:** sentiment and embeddings (D-023), benchmark and sector context (D-026).

## Known biases and limitations (inherited from Phase 1 evidence)

- FNSPID prices: 42% of tickers truncated in 2020, NVDA/META/UNH/BRK-B absent, ticker reuse (NET), open-price convention differences 2006–2008. See `reports/FNSPID_PRICE_AUDIT.md`.
- Survivorship cannot be bounded until a point-in-time universe exists (D-014).
- Origin-bar availability at the cutoff is unverifiable for FNSPID.

## Test evidence (synthetic fixture build, not market data)

`mp3.py build --fixture`: 1,029 samples over 3 synthetic securities. `market_only` rows: range 1,017, gap 1,016, range event 412, gap event 409. News views: 498 (continuous) and 182–183 (event) per variant. Content hash `78011c8dac6b…` reproduces exactly on rebuild. These numbers describe the fixture and carry no information about real markets.
