# MarketPulse to-do list

**Updated:** 2026-12-25 (research complete through the final report: [FINAL_REPORT.md](FINAL_REPORT.md)). Phase plan: [07_IMPLEMENTATION_CHECKLIST.md](planning/07_IMPLEMENTATION_CHECKLIST.md). Methods: [05_RESEARCH_IMPLEMENTATION_PLAN.md](planning/05_RESEARCH_IMPLEMENTATION_PLAN.md). Live view: `scripts/monitor/run_monitor.py` → http://127.0.0.1:8502.

Legend:

- `[x]` done (with evidence);
- `[ ]` to do;
- `[~]` partly done;
- **NEEDS OWNER**: a decision or action only the owner can take.

Work happens on branch `finish-research`. It is not pushed.

---

## Done

| Area | What | Evidence |
|---|---|---|
| Planning | PRD audit, architecture, repository structure, data plan, research plan, risk register, checklist, decision log, CLAUDE.md, three skills | `docs/planning/`, `docs/decisions/DECISION_LOG.md`, `.claude/skills/` |
| Phase 1 | Data feasibility audit: FNSPID, providers, licences | `reports/DATA_SOURCE_DECISION_LOG.md` (CONDITIONAL GO) |
| Phase 2 | Canonical tables. Universe v1 (388 issues), then v2 (413 issues, D-014v2) | `docs/PHASE_2_GATE_DECISION.md` §8 (CONDITIONAL GO) |
| Phase 3 | Forecasting dataset on v1 (697,107 samples) and v2 (696,482 samples). Leakage audit 24/24 on both | `docs/PHASE_3_GATE_DECISION.md` §15 (CONDITIONAL GO) |
| Phase 4 | Baselines C0–C4, E0–E1. v1 clean rerun gives identical outputs (14/14). v2 run on a clean revision | `docs/PHASE_4_GATE_DECISION.md` §12, `docs/PHASE_4_V2_GATE_NOTE.md` |
| Decisions | All method decisions for Phases 5–7 made by delegation (2026-12-20) | Decision log D-016 … D-053 |
| Phase 5 | Specification v1.1, ML and evaluation packages, pre-registration, precheck READY | `docs/PHASE_5_SPECIFICATION.md`, `experiments/preregistrations/phase5_v1.md`, `reports/phase5/precheck.json` |
| Phase 5 | Selection, fit, freeze, joint unlock, test evaluation: ML beats the references on 3 of 4 tasks; loses to C4 on range | `docs/PHASE_5_GATE_DECISION.md` (CONDITIONAL GO) |
| Phase 6 | A/B/C fit, freeze, test evaluation: no value from date-lagged news (P2–P4 equivalent within ±2%, P1 −0.26%) | `docs/PHASE_6_GATE_DECISION.md` (CONDITIONAL GO; verified-time NO-GO) |
| Phase 7 | Calibration, conformal and ACI intervals, H4/H5 (all null after Holm), shift analysis | `docs/PHASE_7_GATE_DECISION.md` (CONDITIONAL GO) |
| Phase 10 | Final report; every number traced to a committed output | `docs/FINAL_REPORT.md` |
| Phase 8a | Historical-replay dashboard and read-only API; test window hidden | `docs/PHASE_8A_DASHBOARD.md` |
| Tools | Live project monitor | `app/monitor/Monitor.py`, D-054 |

---

## Remaining

### A. Housekeeping

- [x] A1. Commit outstanding work so runs record a clean revision (`dirty: false`). Branch `finish-research`.
- [~] A2. Correct stale statements. D-001 is fixed. Still open: D-036 (NVDA presence), data dictionary partition note, package docstring, `mp3.py` help text.
- [ ] A3. D-002: retire or repair `scripts/check_phase0.py` and `scripts/validate_skills.py` (the `docs/phase-0/` files are missing).
- [ ] A4. Add `ruff` and `mypy` to `.venv` (decision entry); run `mypy --strict` and `ruff` on `src/`; fix findings.
- [ ] A5. PRD v2.0.1 errata note for the corrupted §4 formulas (no silent edit of v2.0).
- [ ] A6. Dependency lockfile `requirements-lock.txt` (D-031).

### B. Owner decisions that block research

- [x] B1. D-014v2 universe adopted, v1 kept as reported (owner, 2026-12-20). Phases 2–4 rebuilt on v2.
- [x] B2. D-046 precision rule for equivalence claims (by delegation).
- [x] B3. Phase 5 specification v1.1 ACCEPTED (by delegation, D-051).
- [x] B4. D-016, D-018, D-020, D-023 (sentiment infeasible), D-024, D-027 (proxy), D-028, D-029, D-030, D-031, D-032 (by delegation, 2026-12-20).

### C. Finish Phase 4

- [x] C1. Clean-revision rerun: all 14 outputs identical (gate addendum §12).
- [x] C2. Comparison tools: Diebold–Mariano with Newey–West HAC and HLN, Holm, TOST, block bootstrap, pinball loss (`src/marketpulse/evaluation/`).
- [x] C3. D-020 disposition: JSON run manifests instead of MLflow.

### D. Phase 5: market-only ML

- [x] D1. LightGBM 4.7.0 in `.venv`; Application Control import test passed (D-049).
- [x] D2. `src/marketpulse/ml/`: rolling-origin folds, feature sets F1/F2, M1 ridge/logistic (NumPy), M2 LightGBM, q90 quantile model.
- [x] D3. Pre-registration committed before any real fit.
- [x] D4. Selection on folds (clean `6cd3f9c`, M2_F2 for all tasks), final fit (`cac02b0`) and freeze (`reports/phase5/freeze.json`).
- [~] D5. Tests: fixture end-to-end, determinism, fold isolation, truncation invariance, look-ahead mutation. Label-shuffle sanity still to add.
- [x] D6. Precheck READY (P5-G1 … G7); test evaluation after the joint unlock; gate document `docs/PHASE_5_GATE_DECISION.md`. q90 reporting defect fixed and corrected, labelled (D-057).

### E. Phase 6: news value (the research question)

- [x] E1. Specification v1 and pre-registration: configurations A (market), B (news + calendar), C (market + news); ladder N1 (D-053).
- [x] E2. N2 sentiment: decided infeasible. torch is blocked by Application Control (D-023, D-050).
- [x] E3. Fit A/B/C (`1a3f79c`; A refit identical to Phase 5) and freeze on validation (`reports/phase6/freeze.json`).
- [x] E4. **Single joint test unlock** (D-052) done once: 2026-12-25T10:56:13Z, revision `0d63990`, log commit `cbca4e9`.
- [x] E5. Incremental-value report with negative results in full: `docs/PHASE_6_GATE_DECISION.md`.

### F. Phase 7: reliability and robustness

- [x] F1. Probability calibration: static Platt and isotonic fitted on the calibration partition, online Platt; H5 tested (`reports/phase7/test/`).
- [x] F2. q90 coverage, width and pinball for raw, static conformal, ACI and Q0, per regime and per year (`interval_metrics.csv`, `slices_intervals.csv`).
- [x] F3. Regime proxy (D-027), cut-points frozen on train; H4 tested (no regime difference after Holm).
- [x] F4. Feature, target, error (CUSUM) and news-coverage drift reports (`reports/phase7/test/*_drift.csv`).
- [x] F5. Specification, pre-registration, freeze, reliability report and gate document `docs/PHASE_7_GATE_DECISION.md`.

### G. Phase 8: full dashboard

- [ ] G1. Serve the frozen Phase 5–7 models on universe v2 (prediction-record schema, D-029).
- [ ] G2. Coherence policy (D-024), calibrated probabilities, q90 on cards, news `used_in_forecast` for configuration C.
- [ ] G3. Unlock the test window in the dashboard (allowed now: the joint unlock is logged; `build_serving_store.py --unlock-test`).
- [ ] G4. Tests.

### H. Phase 9: deployment and monitoring (Mode A only)

- [ ] H1. Dockerfile (non-root), `.env.example`, local compose bound to 127.0.0.1.
- [ ] H2. Monitoring checks with synthetic-trigger tests.
- [ ] H3. Mode B, Track P activation, public deployment. **NEEDS OWNER** (blocked by D-022, D-035, licences)

### I. Phase 10: final report

- [x] I1. Final report `docs/FINAL_REPORT.md`: comparisons, news contribution, reliability, limitations, reproducibility; every number traced to a committed output.

### J. Only the owner can do these

- [ ] J1. Choose and pay for a live data provider; provide keys (D-022). **NEEDS OWNER**
- [ ] J2. Obtain written licence answers: Massive §5(g) (D-035), FNSPID authors (D-025 conflict). **NEEDS OWNER**
- [ ] J3. Run the news-latency measurement for ≥ 10 sessions with a live key, so the 20:00 cutoff can be frozen (D-003). **NEEDS OWNER**
- [ ] J4. Recover the Phase 0 documents, or confirm they are gone (D-002). **NEEDS OWNER**
- [ ] J5. Push `finish-research` to the remote (backup). **NEEDS OWNER**
- [ ] J6. Track P forward test (needs 2027 data and Mode B). **NEEDS OWNER**

### K. Tools

- [x] K1. Live project monitor: running jobs, pipeline, to-do, results, decisions, git (D-054).
