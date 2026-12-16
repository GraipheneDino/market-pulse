# 07 · Phase-by-phase implementation checklist

**Date:** 2026-12-16. The phases follow PRD §15 (**REQ**), with a recovery phase inserted first.

**Rule:** a phase starts only when its **Blocked by** decisions are ACCEPTED, and ends only when its gate evidence exists. Evidence means a file path, a test run, a report or a hash. A plan to run a test is not evidence.

---

## Phase R · Repository recovery (new, before everything)

**Blocked by:** none.

- [ ] `git init`, a baseline commit, a private remote (D-001)
- [ ] Add `.claude/settings.local.json` to `.gitignore`
- [ ] Owner attempts recovery of the missing Phase 0 files (D-002)
- [ ] If they are unrecoverable, update the README links, and retire or repair `check_phase0.py` and `validate_skills.py`
- [ ] Decide D-000 (PRD vs pilot precedence)

**Gate:** Git history exists. D-000 is ACCEPTED. Both validators pass or are formally retired.

---

## Phase 0 · Specification freeze (PRD §15)

**Blocked by:** D-000.

- [ ] Accept or amend D-003 to D-010 and D-018, then write `configs/contract/target_contract_v1.yaml` with its hash
- [ ] Fix the corrupted PRD formulas (audit §10) in a PRD v2.0.1 errata note. Do not silently edit v2.0.
- [ ] Write a pre-registration skeleton for P1–P4 (D-016). δ (D-017) can wait until before unlock.
- [ ] Move `PRD.md` to `docs/PRD.md` (tracked move)

**Gate:** Two developers could compute the same origin, cutoff, target session, R, G, threshold and event from the contract alone. Check this with a paper walkthrough on 3 dated examples, including an early close and a DST boundary.

---

## Phase 1 · Data feasibility and FNSPID audit

**Blocked by:** Phase 0 gate.

- [ ] `pyproject.toml` and lockfile with minimal dependencies: pandas, pyarrow, duckdb, exchange_calendars, pandera, pytest, ruff, mypy (D-019, D-011, D-031)
- [ ] `core/`: time contract, calendar wrapper, `issue_id` model, errors, JSON logging, with unit tests including the calendar fixtures and DST
- [ ] Snapshot store with manifests
- [ ] Download FNSPID into `data/raw/fnspid/<snapshot>/` and track the manifest
- [ ] **Freeze the candidate test boundary (D-015) before any target statistic**
- [ ] Run audit checks N1–N13 and P1–P6 ([data plan §A.3](04_DATA_FEASIBILITY_PLAN.md)), including the DST-signature test
- [ ] Sample verification per stratum (A.5), then fix the D-012 parameters
- [ ] Licence assessment (D-025)
- [ ] Provider probes from the intended environment (Part B) → D-022
- [ ] Power counts → choose a fallback rung E1, E2 or E3

**Gate:**

- The audit report exists with counts and percentages per check and class.
- The classification rules are frozen and hashed.
- The fallback rung is recorded.
- The provider feasibility verdict is recorded, even if it is "none qualifies".

---

## Phase 2 · Data engineering

**Blocked by:** Phase 1 gate. D-006, D-008, D-010, D-014.

- [ ] Staged and curated tables for prices and news, preserving the raw fields
- [ ] Pandera schemas plus semantic checks, quarantine tables, validation report
- [ ] Timestamp classification module (rules from config)
- [ ] Exact deduplication. Near-dedup is deferred to Phase 6.
- [ ] Corporate-action handling and the adjustment basis
- [ ] Research universe table, point-in-time

**Gate:** The curated tables rebuild from raw with an identical hash. Every validation check has a triggering fixture. Row conservation holds.

---

## Phase 3 · Forecasting dataset construction

**Blocked by:** Phase 2 gate. D-007, D-009, D-015 frozen.

- [ ] Range, gap and event targets: Python plus an independent DuckDB SQL implementation, 100% agreement
- [ ] Market feature registry plus implementation
- [ ] News feature N1 (activity) plus implementation
- [ ] Split file plus hash. Test rows physically separated. Access log.
- [ ] **Leakage suite** (research plan §11), all items green

**Gate:** The leakage suite passes. Target agreement is 100%. The eligible-sample report exists, with counts, exclusions and prevalence outside test only.

---

## Phase 4 · Statistical baselines

**Blocked by:** Phase 3 gate.

- [ ] B1–B7 (B8 optional) for T1–T4
- [ ] Evaluation harness: pinball, MAE, RMSE, Brier, log loss, PR-AUC, calibration diagnostics
- [ ] Comparison tooling: per-date differentials, DM-HAC, block bootstrap, Holm. Unit-tested on simulated data with known effects.
- [ ] MLflow tracking (D-020)

**Gate:** Validation-period baseline report, range and gap separately.

---

## Phase 5 · Market-only ML

**Blocked by:** Phase 4 gate. Pre-registered search budget.

- [ ] Linear, RF, LightGBM, XGBoost for T1–T4 (quantile objectives for T1 and T2)
- [ ] Walk-forward evaluation
- [ ] Feature importance (permutation on validation) described as association

**Gate:** ML is compared with the strongest baseline on validation, with seeds and configs recorded.

---

## Phase 6 · News integration

**Blocked by:** Phase 5 gate. Fallback rung chosen. D-023, D-030.

- [ ] Near-dedup (labelled sample), relevance scoring
- [ ] FinBERT: throughput benchmark, then headline inference over the universe
- [ ] Configurations B and C. Ladder N1, then N2, then optionally N3.
- [ ] D-017 δ set, pre-registration finalised, models frozen
- [ ] **Single test unlock** → P1–P4 report including equivalence

**Gate:** An incremental-value report per target and per timestamp class, with negative results reported in full.

---

## Phase 7 · Reliability and robustness

**Blocked by:** Phase 6 models frozen. D-027, D-028.

- [ ] Static and online calibration, H4 and H5 tests
- [ ] q90 coverage, width and pinball by regime
- [ ] Shift analysis (research plan §10)

**Gate:** The reliability report is separate from the error report (PRD §15 Phase 7).

---

## Phase 8 · Dashboard and API

**Blocked by:** Phase 4 (for a baseline-only UI). D-021, D-024, D-029.

- [ ] Prediction store, status rules, coherence policy
- [ ] FastAPI read-only endpoints plus contract tests
- [ ] Streamlit pages (PRD §11), mode banner, news `used_in_forecast` vs `context_only`
- [ ] Replay no-future test

**Gate:** A user can complete the core workflow on Mode A data. Valid, Degraded and Unavailable each render correctly.

---

## Phase 9 · Deployment and monitoring

**Blocked by:** Phase 8 gate. D-022 for Mode B, otherwise Mode A only.

- [ ] Docker (non-root), environment-based secrets, `.env.example`
- [ ] Deploy Mode A
- [ ] Mode B only if D-022 passes: scheduler, append-only hash-chained log, Track P activation
- [ ] Monitoring alarms with synthetic trigger tests

**Gate:** The app runs reproducibly in its declared mode. Mode B claims are backed by provider evidence.

---

## Phase 10 · Final evaluation

- [ ] Final report: comparisons, news contribution, reliability, limitations, reproducibility instructions
- [ ] Every claim traced to a run manifest (PRD §19)
