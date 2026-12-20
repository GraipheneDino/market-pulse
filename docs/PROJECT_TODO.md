# MarketPulse to-do list

**Updated:** 2026-12-20. Phase plan: [07_IMPLEMENTATION_CHECKLIST.md](planning/07_IMPLEMENTATION_CHECKLIST.md). Methods: [05_RESEARCH_IMPLEMENTATION_PLAN.md](planning/05_RESEARCH_IMPLEMENTATION_PLAN.md).

Legend: `[x]` done (with evidence) · `[ ]` to do · `[~]` partly done · **NEEDS OWNER** = a decision or action only the owner can take.

---

## Done

| Area | What | Evidence |
|---|---|---|
| Planning | PRD audit, architecture, repository structure, data plan, research plan, risk register, checklist, decision log, CLAUDE.md, three skills | `docs/planning/`, `docs/decisions/DECISION_LOG.md`, `.claude/skills/` |
| Repository | Git initialised and in use | commits `f354bdb` … `616e735` |
| Phase 1 | Data feasibility audit: FNSPID, providers, licences | `reports/DATA_SOURCE_DECISION_LOG.md` (CONDITIONAL GO) |
| Phase 2 | Canonical tables, universe v1 (388 issues) | `docs/PHASE_2_GATE_DECISION.md` (CONDITIONAL GO) |
| Phase 3 | Forecasting dataset (697,107 samples), real-data leakage audit 24/24 | `docs/PHASE_3_GATE_DECISION.md` (CONDITIONAL GO) |
| Phase 4 | Baselines C0–C4, E0–E1 on real data | `docs/PHASE_4_GATE_DECISION.md` (CONDITIONAL GO), run `475cdeed…` |
| Decisions | Pending decisions made by delegation (2026-12-16), then reviewed | `docs/decisions/DELEGATED_DECISIONS_REVIEW_2026-12-17.md` |
| Phase 5 | Specification drafted | `docs/PHASE_5_SPECIFICATION.md` (PROPOSED) |
| Phase 8a | Historical-replay dashboard + read-only API; test window hidden | `docs/PHASE_8A_DASHBOARD.md`, 274 tests passing |
| Docs | Handbook, README refresh | `docs/MARKETPULSE_HANDBOOK.md` |

---

## Remaining

### A. Housekeeping (no blockers)

- [ ] A1. Commit outstanding work so later runs record a clean revision (`dirty: false`).
- [ ] A2. Correct stale statements: D-001 (Git exists), D-036 (NVDA is present), data dictionary partition note, package docstring, `mp3.py` help text.
- [ ] A3. D-002: retire or repair `scripts/check_phase0.py` and `scripts/validate_skills.py` (the `docs/phase-0/` files are missing).
- [ ] A4. Add `ruff` and `mypy` to `.venv` (decision entry); run `mypy --strict` and `ruff` on `src/`; fix findings.
- [ ] A5. PRD v2.0.1 errata note for the corrupted §4 formulas (no silent edit of v2.0).
- [ ] A6. Dependency lockfile (D-031).

### B. Owner decisions that block research

- [ ] B1. **D-014v2** deny-list universe (review recommends accepting). If accepted: rebuild Phases 2–4 and the serving store on v2; report v1 alongside. **NEEDS OWNER**
- [ ] B2. **D-046** precision rule for equivalence claims. **NEEDS OWNER**
- [ ] B3. Accept the **Phase 5 specification** (with amendments: q90 outputs for intervals, compute budget). **NEEDS OWNER**
- [ ] B4. Method decisions for Phases 6–7: D-016 (tests: DM-HAC, bootstrap, Holm, TOST), D-018 (pooled models), D-023 (sentiment model), D-027 (regimes; needs a benchmark proxy because D-026 is open), D-028 (calibration protocol), D-030 (near-duplicate threshold), D-024 (output coherence), D-029 (prediction record schema). **NEEDS OWNER**

### C. Finish Phase 4

- [ ] C1. Rerun `mp4.py run` on a clean revision; confirm identical metrics.
- [ ] C2. Add the checklist's missing comparison tools: Diebold–Mariano with Newey–West HAC, Holm correction, TOST, pinball loss.
- [ ] C3. Record the D-020 disposition (run manifests instead of MLflow).

### D. Phase 5: market-only ML

- [ ] D1. Install LightGBM in `.venv` (decision entry, Application Control import test).
- [ ] D2. `src/marketpulse/ml/`: rolling-origin folds, feature sets F1/F2, M1 regularised linear (NumPy), M2 LightGBM, q50 and q90 outputs.
- [ ] D3. Pre-registration committed before any real fit.
- [ ] D4. Selection on folds (no test access); final fit on train; validation report.
- [ ] D5. Tests: fixture end-to-end, fit isolation, label-shuffle sanity, truncation invariance.
- [ ] D6. Precheck and gate document.

### E. Phase 6: news value (the research question)

- [ ] E1. Phase 6 specification and pre-registration: configurations A (market), B (news), C (market + news); ladder N1 activity → N2 sentiment.
- [ ] E2. N2 sentiment, only if D-023 is decided and the model's licence and dependencies pass.
- [ ] E3. Select B and C models on validation; freeze.
- [ ] E4. **Single test unlock**: P1–P4 (C vs A) and the Phase 5 comparisons (ML vs strongest baseline), with DM-HAC, bootstrap CIs, Holm and equivalence.
- [ ] E5. Incremental-value report, negative results in full; gate document.

### F. Phase 7: reliability and robustness

- [ ] F1. Probability calibration (Platt, isotonic) fitted on the calibration partition; static vs online (H5).
- [ ] F2. q90 coverage, width and pinball; per regime and per year.
- [ ] F3. Regime definition (D-027) and the H4 test.
- [ ] F4. Shift analysis: feature drift (PSI, Wasserstein), target and error drift, news-coverage drift, CUSUM.
- [ ] F5. Reliability report and gate document.

### G. Phase 8: full dashboard

- [ ] G1. Serve the frozen Phase 5–7 models (prediction-record schema, D-029).
- [ ] G2. Coherence policy (D-024), calibrated probabilities, q90 on cards, news `used_in_forecast` for configuration C.
- [ ] G3. Unlock the test window in the dashboard after the Phase 6 unlock.
- [ ] G4. Tests.

### H. Phase 9: deployment and monitoring (Mode A only)

- [ ] H1. Dockerfile (non-root), `.env.example`, local compose bound to 127.0.0.1.
- [ ] H2. Monitoring checks with synthetic-trigger tests.
- [ ] H3. Mode B, Track P activation, public deployment. **NEEDS OWNER** (blocked by D-022, D-035, licences)

### I. Phase 10: final report

- [ ] I1. Final report: comparisons, news contribution, reliability, limitations, reproducibility; every number traced to a manifest.

### J. Only the owner can do these

- [ ] J1. Choose and pay for a live data provider; provide keys (D-022).
- [ ] J2. Obtain written licence answers: Massive §5(g) (D-035), FNSPID authors (D-025 conflict).
- [ ] J3. Run the news-latency measurement for ≥ 10 sessions with a live key, so the 20:00 cutoff can be frozen (D-003).
- [ ] J4. Recover the Phase 0 documents, or confirm they are gone (D-002).
- [ ] J5. Push to the remote (backup).
- [ ] J6. Track P forward test (needs 2027 data and Mode B).
