# Phase 8a: Historical-replay dashboard

Status: built 2026-12-17 on universe v1 and the Phase 4 baselines. Mode A (historical replay) only. Mode B (live) is blocked because no operational provider is decided (D-022).

The dashboard shows what the Phase 4 reference baselines would have forecast on a past date, using only information available at that date's cutoff. It is a research viewer, not a current forecast and not advice.

## Run it

```powershell
# one-time: dependencies (D-047)
.venv\Scripts\python -m pip install "streamlit>=1.40" "fastapi>=0.110" "uvicorn>=0.30" "httpx>=0.27"

# build the serving store (~20 s, ~150 MB; rebuild after any Phase 3 or Phase 4 rerun)
.venv\Scripts\python scripts/phase8/build_serving_store.py

# start API + UI, both on 127.0.0.1
.venv\Scripts\python scripts/phase8/run_dashboard.py
```

The UI runs at <http://127.0.0.1:8501> and the API at <http://127.0.0.1:8765/api/v1/system/health>. `--api-only` starts just the API. The two manual commands are in the launcher's docstring.

| Environment variable | Default | Purpose |
|---|---|---|
| `MARKETPULSE_SERVING_ROOT` | `data/serving` | Store root; the API serves the store named in `CURRENT` |
| `MARKETPULSE_DASHBOARD_CONFIG` | unset | Config whose `display` block sets window sizes |
| `MARKETPULSE_API_URL` | `http://127.0.0.1:8765` | Where the UI finds the API |
| `MARKETPULSE_WATCHLIST_PATH` | `data/dashboard/watchlist.json` | Saved watchlist (gitignored) |

## Architecture

```text
Phase 3 build + Phase 4 run + curated tables
        │  scripts/phase8/build_serving_store.py  (filter 1: nothing after visible_until is written)
        ▼
data/serving/<store_id>/  forecasts · samples_meta · outcomes · bars · news · securities · metrics/ · manifest.json
        │  src/marketpulse/serving/  (filter 2: every query clamps or refuses dates after visible_until)
        ▼
FastAPI  src/marketpulse/api/app.py   /api/v1/...  (filter 3: 409 for dates after visible_until)
        │  HTTP only (D-021)
        ▼
Streamlit  app/Home.py + app/pages/   (date picker capped at visible_until)
```

Store id: `<universe>-p4-<Phase 4 run hash[:10]>-vis-<visible_until>`. The manifest records the Phase 3 lineage hash, the Phase 4 run hash, the source revision, the baseline-config hash, row counts and a logical SHA-256 per table.

Models shown, from `configs/dashboard/v1.yaml`, following the Phase 5 reference choice:

| Task | Primary | Reference models shown alongside |
|---|---|---|
| Intraday range | C3_ewma_5 | C4_har_inspired, C0_persistence |
| Overnight gap | C2_median_20 | C0_persistence |
| Range event | E1_logistic | E0_smoothed |
| Gap event | E1_logistic | E0_smoothed |

## API (`/api/v1`, GET only)

| Endpoint | Returns |
|---|---|
| `system/health` | store id, mode, `visible_until`, input hashes, models, caveats, table rows |
| `securities?as_of=` | universe members on that date |
| `forecast/{id}?origin=` | four separate cards: value, status, reasons, model and version, reference-model values, event threshold |
| `forecast/{id}/history?start=&end=` | forecast vs realised per task; realised values only for targets within the boundary |
| `risk/{id}?origin=` | the two event cards plus threshold provenance |
| `news/{id}?origin=&window=` | headlines eligible at the origin under the lag rule; `used_in_forecast=false` |
| `market/{id}?start=&end=` | daily bars and data-quality flags |
| `replay/{id}?origin=` | bars ≤ T, eligible news, forecast; no outcome |
| `outcome/{id}?origin=` | realised outcome; 409 if the target session is past the boundary |
| `reliability` / `reliability/{id}?as_of=` | Phase 4 published aggregates / per-security MAE and Brier over the last 60 targets up to `as_of` |

Every response carries `mode`, `as_of`, `visible_until`, `evidence_status`, `store_id` and `caveats`. Status codes: 404 unknown security or non-sample origin, 422 malformed date, 409 date past the boundary. Security ids contain `#`, so encode it as `%23` (for example `AAPL%230`).

## Pages

| Page | Content |
|---|---|
| Overview | Date and security pickers; four separate cards (range %, gap %, P(unusual range), P(unusual gap)); data freshness; recent reliability |
| Equity detail | Price with high-low band; range and gap forecast vs realised; event probabilities with event markers; news context; per-security reliability; data-quality flags |
| Watchlist | Up to 12 securities, the four forecasts each at one origin |
| Historical replay | (1) information at the cutoff, (2) forecast, (3) outcome, hidden until toggled |
| Model reliability | Phase 4 aggregate metrics by partition, head-to-head with CIs and verdicts, equal-mass reliability tables (descriptive, not Phase 7 calibration), coverage |
| Data and limits | Sources and licences, store lineage, gate status, limitations |

UI rules (PRD §11): range and gap are never combined, there is no composite confidence score, and every card names its model and version. An Unavailable card shows "No forecast" and its reason code, never a number.

## Status of a card

| Status | When |
|---|---|
| Unavailable | The primary model produced no value (reason code shown, for example `insufficient_history`, `origin_value_missing`) |
| Degraded | A value exists, but the target session is an early close or the ticker mapping is not effective-dated |
| Valid | Otherwise |

Caveats that apply to every row are shown in a banner rather than downgrading each card: unverified bar finalisation time, v1 survivorship, and date-only news. Target-session attributes inferred from target-day data, such as a dividend ex-date, never affect status, because using them would be look-ahead.

## Visibility policy (D-048)

- Nothing dated after **2021-12-30** is served. That covers bars, forecasts (by origin), outcomes (by target session), news (by source date) and membership.
- Published Phase 4 aggregate metrics, including the test-partition aggregates the Phase 4 run already reported, stay visible. Row-level test data does not.
- The forecast made at the last visible origin is shown. Its target session lies after the boundary, so its outcome returns 409.
- Unlock: `build_serving_store.py --unlock-test` refuses (exit 3) unless `reports/phase5/test_access_log.jsonl` holds an entry with `utc`, `revision` and `preregistration_sha256`. Every unlock is appended to `reports/phase8/unlock_log.jsonl`.

## Tests

| File | What it covers |
|---|---|
| `tests/unit/test_serving.py` | Build filter per table; no body column; status and units; four cards; Unavailable and Degraded; news eligibility window; **defence tests on a deliberately leaky store** (data to 2023, manifest says 2022-12-30) |
| `tests/integration/test_api.py` | Every endpoint on clean and leaky stores: envelope; no late date anywhere in the response; 404, 409 and 422; `#` encoding; read-only; unlock refusal |
| `tests/integration/test_streamlit_app.py` | Every page renders with the banner; four cards; no number when Unavailable; Degraded chip; date cap; replay hides the outcome until toggled; news is context only; watchlist persists; API unreachable shows an error |

Fixtures come from the synthetic Phase 3 and Phase 4 runs, with the boundary at 2022-12-30 (the fixture validation end) so the fixture's 2023 test window must be masked.

Mutation check, run 2026-12-17. Four query-layer guards were each removed in turn; the defence tests failed every time, and the file was restored afterwards.

| Guard removed | Test that failed |
|---|---|
| Market clamp | API no-late-date test on the leaky store |
| History outcome mask | History defence test |
| `forecast_cards` date check | API 409 test for `risk` |
| News eligibility upper bound | Replay inputs test |

## Limitations

- **Historical only.** There is no live data, so there is no current forecast.
- **Universe v1** carries the survivorship bias of the EDGAR current-ticker filter. D-014v2 is proposed; adopting it means rebuilding Phase 2–4 and then the store.
- **News is sparse.** FNSPID headlines are uneven by ticker and year; for example, AAPL has eligible headlines only for March–June 2020. An empty panel is not evidence that there was no news.
- **Per-security reliability** uses 60 targets. It is descriptive, not a test.
- **Access.** The dashboard is for the owner only, on localhost. FNSPID (CC BY-NC 4.0, D-025) and provider terms (D-035) do not permit a public deployment.
- **Linting.** ruff and mypy are not installed in `.venv`, so the new code has not been checked with `mypy --strict`.
