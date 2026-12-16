# 06 · Risk register

**Date:** 2026-12-16 · **Scale:** Likelihood (L) and Impact (I) are scored 1–3. Severity = L × I, where 6–9 is Critical, 3–4 is High, 1–2 is Medium. The scores are a planning judgement, not a measurement.

| ID | Risk | Cat. | L | I | Sev | Early indicator | Mitigation | Linked |
|---|---|---|---|---|---|---|---|---|
| K-01 | Loss of project artifacts: Phase 0 docs already lost, no VCS | Engineering | 3 | 3 | **9** | Already occurred (R-01) | `git init` before any other work. Remote backup. Recover the Phase 0 files if possible. | D-001, D-002 |
| K-02 | FNSPID timestamps are mostly date-level or placeholder | Data | 3 | 3 | **9** | Placeholder-midnight rate (N2) | Classification A/B/C, fallback ladder E1–E3 | D-012, D-013 |
| K-03 | "UTC" label is wrong (effective timezone is ET or mixed) | Data | 2 | 3 | **6** | DST-signature test (A.4) | Per-publisher timezone inference. Fails → Class C. | D-012 |
| K-04 | Too few Class A observations to test H1–H3 | Research | 2 | 3 | **6** | Power counts at audit exit | Pre-declared fallback ladder. Negative feasibility documented. | D-016 |
| K-05 | No operational provider meets the cutoff, timestamp and licence requirements from the owner's environment | Data/Ops | 2 | 3 | **6** | Probe results P-2, P-5, P-6, P-7 | Mode A plus a demo-labelled UI (PRD §14.3) | D-022 |
| K-06 | Licence conflict on FNSPID, and publisher copyright on article text | Legal | 2 | 3 | **6** | Conflicting statements already observed | Non-commercial use. Never display bodies. Attribution. | D-025 |
| K-07 | Look-ahead leakage through features, thresholds, back-adjusted price filters or updated article text | Research | 2 | 3 | **6** | Leakage suite failures | Mandatory suite (research plan §11). Content-drift check N12. | — |
| K-08 | PRD v2 and the Phase 0 pilot diverge unresolved, leaving two incompatible contracts | Governance | 3 | 2 | **6** | Code written against either contract before D-000 | Decide D-000 before Phase 2 | D-000 |
| K-09 | Test-period contamination by repeated looks or audit statistics | Research | 2 | 3 | **6** | Target statistics computed before the split freeze | Freeze the split before target statistics. Test access log. | D-015 |
| K-10 | Survivorship and news-selection bias in the universe | Research | 3 | 2 | **6** | P5 delisting share is low | Point-in-time membership, or documented bounding | D-014 |
| K-11 | Ticker reuse merges different issuers | Data | 2 | 2 | 4 | N8 reuse detections | `issue_id` identity model | D-010 |
| K-12 | Corporate actions create artificial gaps or ranges | Data | 2 | 2 | 4 | P3 split-like jumps | Adjustment policy, ex-date flags | D-006 |
| K-13 | Unusual events are too rare in the calibration slice | Research | 2 | 2 | 4 | Expected event count per slice | Size the slice from expected counts. Report CIs. | D-028 |
| K-14 | Multiple-comparison inflation and forking paths | Research | 2 | 2 | 4 | Unregistered experiments cited | Pre-registration, Holm correction, labelled exploratory runs | D-016 |
| K-15 | News coverage drift masquerades as market distribution shift | Research | 3 | 1 | 3 | Publisher-by-year matrix (N7) | Coverage-drift analysis reported separately | — |
| K-16 | FinBERT compute infeasible on CPU at the 15.7M scale | Engineering | 2 | 2 | 4 | Throughput benchmark | Headline-only, deduplicate first, restrict to universe × period | D-023 |
| K-17 | Pretrained text models carry post-origin knowledge | Research | 1 | 2 | 2 | Model corpus date later than the test period | Record corpus cutoffs. Prefer models trained before the test period. | U-10 |
| K-18 | Scale (29.6 GB) exceeds memory | Engineering | 2 | 1 | 2 | OOM during ingest | DuckDB out-of-core, partitioned Parquet | D-019 |
| K-19 | Inconsistent outputs shown to users (quantile crossing, P90 vs event probability) | Product | 2 | 2 | 4 | Crossing rate in validation | Coherence policy | D-024 |
| K-20 | Deployment mistaken for evidence of reliability | Product | 2 | 2 | 4 | UI without a mode banner | Mode banner, status rules, the PRD §14.3 gate | — |
| K-21 | Scope creep, with advanced NLP or deployment before baselines | Delivery | 2 | 2 | 4 | Phase skipped | Phase gates in the checklist | — |
| K-22 | Secrets committed | Security | 1 | 3 | 3 | — | `.gitignore` (present), `.env.example`, optional secret scan | — |
| K-23 | Dependency drift breaks reproducibility | Engineering | 2 | 1 | 2 | Unpinned installs | Lockfile, recorded environment in run manifests | D-031 |
| K-24 | The FNSPID gap (2024–2026) confounds model change with source change in later evaluation | Research | 3 | 1 | 3 | — | Keep Track R and Track P results separate | D-000 |

**Review cadence:** at every phase gate, and whenever an early indicator fires.
