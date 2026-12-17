# Phase 4 precheck report: Statistical Baselines

**Updated:** 2026-12-16 after Phase 2 and Phase 3 real builds · **Machine-readable:** [`reports/phase4/precheck.json`](../reports/phase4/precheck.json) · regenerate with `python scripts/phase4/mp4.py precheck --json reports/phase4/precheck.json`

## Result: **READY**

| ID | Prerequisite | Status | Evidence |
|---|---|---|---|
| G01 | Phase 2 gate explicitly GO for the research track | **PASS** | docs/PHASE_2_GATE_DECISION.md: CONDITIONAL GO |
| G02 | Phase 2 canonical outputs satisfy the Phase 3 input contract | **PASS** | all present (contract checked at build) |
| G03 | Phase 3 rerun on real Phase 2 inputs (not --fixture) | **PASS** | data\processed\phase3\lineage.json |
| G04 | Phase 3 gate approves real market_only views | **PASS** | docs/PHASE_3_GATE_DECISION.md executive decision: CONDITIONAL GO |
| G05 | Real dataset manifests, counts, coverage, distributions, missingness, exclusions, leakage results | **PASS** | reports under data\processed\phase3\reports; reports/phase3/real_leakage_check.json |
| G06:D-000 | D-000 ACCEPTED | **PASS** | ACCEPTED 2026-12-16 (decided by Claude Code on the owner's explicit delegation: "Make the pending decisions"). The proposed decision below i |
| G06:D-014 | D-014 ACCEPTED | **PASS** | ACCEPTED 2026-12-16 (by delegation). Universe `mp-universe-liquid200-v1`: |
| G06:D-017 | D-017 ACCEPTED | **PASS** | ACCEPTED 2026-12-16 (by delegation): **δ = 2% relative reduction in the primary loss** (MAE for continuous targets, Brier for events), compa |
| G06:D-034 | D-034 ACCEPTED | **PASS** | ACCEPTED 2026-12-16 (by delegation). |
| G07 | Train / validation / calibration / test boundaries frozen | **PASS** | {"test": "ACCEPTED", "calibration": "ACCEPTED", "validation": "ACCEPTED", "train": "ACCEPTED"} |
| G08 | Rolling-origin / refit schedule ACCEPTED (D-041) | **PASS** | configs/baselines/baselines_v1.yaml schedule.status = ACCEPTED |
| G09 | Baseline configuration ACCEPTED (D-040) | **PASS** | status = ACCEPTED |
| G10 | Final test period untouched by model selection | **PASS** | existing real run: fit_partitions=['train'], config unchanged since run=True |
| G11 | Git source revision recorded | **PASS** | HEAD 3ba3d63c75aff46a750adf8d4d6d0a360ffb3a8c (working tree dirty) |

The earlier BLOCKED result of the same day is retained below for traceability.

---

## Earlier precheck (code-only phase): BLOCKED

## Result (earlier): **BLOCKED**. No baseline may be fitted on real data.

`mp4.py precheck` exits **3**. 11 of 12 critical checks are not PASS.

| ID | Prerequisite (spec §2.1) | Status | Evidence |
|---|---|---|---|
| G01 | Phase 2 gate explicitly GO | **FAIL** | `docs/PHASE_2_GATE_DECISION.md` absent; Phase 2 never started |
| G02 | Phase 2 outputs satisfy the Phase 3 input contract | **BLOCKED** | Missing: Phase 2 gate, canonical bars, security master, canonical news, coverage intervals |
| G03 | Phase 3 rerun on real inputs (not `--fixture`) | **FAIL** | No `data/processed/*/lineage.json` with `input == phase2`; only `fixture_build` exists |
| G04 | Phase 3 gate approves real `market_only` views | **FAIL** | `docs/PHASE_3_GATE_DECISION.md` executive decision: NO-GO |
| G05 | Real manifests, counts, coverage, distributions, missingness, exclusions, leakage results | **BLOCKED** | Requires G03 |
| G06 | D-000 (PRD vs pilot precedence) ACCEPTED | **FAIL** | UNRESOLVED |
| G06 | D-014 (research universe) ACCEPTED | **FAIL** | UNRESOLVED |
| G06 | D-017 (equivalence margin) ACCEPTED | **FAIL** | UNRESOLVED |
| G06 | D-034 (open-price convention) ACCEPTED | **FAIL** | UNRESOLVED |
| G07 | Train / validation / calibration / test boundaries frozen | **FAIL** | Test ACCEPTED (2022-01-03 to 2023-12-28); train, validation and calibration UNFROZEN |
| G08 | Rolling-origin / refit schedule ACCEPTED | **BLOCKED** | D-041 UNRESOLVED (`configs/baselines/baselines_v1.yaml` `schedule.status`). Spec §6.2 stop condition. |
| G09 | Baseline configuration accepted (non-critical) | **NEEDS REVIEW** | D-040 PROPOSED |
| G10 | Final test period untouched by model selection | **PASS** | No model has ever been fitted on real data; no Phase 4 real run manifest exists |
| G11 | Git source revision recorded | **PASS** | HEAD `db5ef133ecf419f946acedd3d7f3573b03ccc711` on `main`. **Working tree dirty**: prompt files moved to `claude-prompts/`, plus this session's uncommitted Phase 4 work. |

## Additional finding: intermittent test error (NEEDS REVIEW)

- During preflight, one full-suite run reported **"7 errors in 5.02 s"**, against about 12 s for a normal run.
- The next 27 runs all passed (117, then 163 after the Phase 4 additions).
- 7 equals the number of tests sharing the `tests/leakage/test_phase3_end_to_end_leakage.py` module fixture, which uses pytest's `tmp_path_factory`.
- Most likely cause (unconfirmed): a concurrent pytest session, such as an IDE test runner, sharing the `pytest-of-<user>` temp root, with its retention cleanup removing the fixture directory.
- **The error was not reproduced, so no change was made.** CI should run tests with an isolated `--basetemp`.

## What was done instead (permitted by the prompt)

Baseline code was implemented and tested **only on deterministic synthetic arrays and the Phase 3 synthetic fixture**. No synthetic number is reported anywhere as financial performance. Every fixture output is stamped `SYNTHETIC - NOT PERFORMANCE EVIDENCE` and is written only under the gitignored `data/` folder. The `mp4.py` CLI refuses to write fixture outputs under `reports/`.

See [PHASE_4_GATE_DECISION.md](PHASE_4_GATE_DECISION.md).
