# Phase 6 specification: does news add predictive value? (v1)

**Status:** ACCEPTED 2026-12-20 by delegation (D-053; owner, 2026-12-20: "Decide by delegation").
**Inputs:** the frozen Phase 5 outputs (`reports/phase5/`), the Phase 3 v2 build (`data/processed/phase3_v2`).
**Config:** [configs/ml/phase6_v1.yaml](../configs/ml/phase6_v1.yaml).
**Runner:** [scripts/phase6/mp6.py](../scripts/phase6/mp6.py) with [src/marketpulse/ml/phase6.py](../src/marketpulse/ml/phase6.py).
**Pre-registration:** [experiments/preregistrations/phase6_v1.md](../experiments/preregistrations/phase6_v1.md).

## 1. Question and the claims it can support

- **H1 (range) and H2 (gap):** does adding FNSPID news activity, as known at the forecast cutoff, to the market-only model reduce next-session forecast loss? (REQ, research plan §7.)
- **H3:** is any value target-specific (range vs gap)? Descriptive only.
- **Scope of any claim (ACCEPTED, D-039, Phase 3 gate):**
  - Only one news class exists: FNSPID **date-only** records, lagged to the cutoff of the first session strictly after the record's date (`date_only_lagged`).
  - Verified-time news (Class A) is NO-GO, so "news within the cutoff window" cannot be tested.
  - A positive result reads "date-only lagged FNSPID headline activity adds value for task X". A null or negative result says nothing about timely news.
- **Never:** causal language about news; "news improves forecasts" without the Holm-corrected P1–P4 result; pooling timestamp classes (D-013).

## 2. Data

| Item | Value |
|---|---|
| Universe, build, split | As Phase 5: universe v2 (413 issues), `data/processed/phase3_v2`, `configs/splits/split_v1.yaml` (FINAL) |
| Row set | The Phase 5 row set per task (the `market_only` view). A, B and C are scored on **identical rows**; the row index hash is recorded |
| News features | `data/processed/phase3_v2/features/news_date_only_lagged.parquet`, joined on `sample_id` |
| Label firewall | Test labels stay null in every stage except `evaluate`, which needs the logged joint unlock (D-052) |

## 3. Configurations

| Configuration | Features | Model |
|---|---|---|
| **A** market only | The Phase 5 primary model's feature set | The Phase 5 primary model: **its frozen predictions**. A refit from scratch checks determinism |
| **B** news + calendar | N1 news features + 4 issue-agnostic calendar features: target weekday, target month, early-close flag, hours from the cutoff to the next open. **No price history** | A's family, hyperparameters and rounds |
| **C** market + news | A's features ∪ N1 | A's family, hyperparameters and rounds |

**Ceteris paribus rule.** B and C reuse A's model family, hyperparameters, number of boosting rounds and seed. No separate search is run for B or C.

- **Why:** a configuration-specific search would mix the effect of news with the effect of extra tuning. Holding the learner fixed isolates the feature effect.
- **Cost:** news might pay off with different hyperparameters. This is a pre-declared limitation (amendment 2), not a search done after the fact.

## 4. News feature ladder

| Rung | Status | Content |
|---|---|---|
| **N1** activity | Built | For windows w ∈ {1, 5, 20} sessions: article count, distinct duplicate groups, distinct publishers. Plus hours since the last article (20-session window), activity ratio (`count_1` / mean over the previous 20 origins), and has-news indicators for w = 1 and w = 5. 13 features |
| N2 sentiment | **Infeasible** | FinBERT needs torch, which Windows Application Control blocks (D-023, D-050) |
| N3 embeddings | Not applicable | Conditional on N2 showing validation value |

**Definitions:** [PHASE_3_DATA_DICTIONARY.md §5](PHASE_3_DATA_DICTIONARY.md).

- Window w covers articles with `available_at ∈ (cutoff(t−w), cutoff(t)]`.
- For date-only news, w = 1 at origin t therefore holds the articles dated from session t−1 up to the day before session t.
- **Zero-news encoding (Phase 3 rule):**
  - counts are 0 where coverage is observed and no article is eligible;
  - counts are **null** where coverage is missing;
  - the has-news indicators are explicit features.
- M1 imputes with fit-row medians plus missing indicators. LightGBM handles missing values natively.

## 5. Fit

- Every configuration is fitted on the **train partition only** (target sessions 2010-01-04 to 2018-12-28) and predicts validation, calibration and test.
- **Determinism check:** A is refitted with Phase 5's final settings.
  - `fit.json` records whether the refit equals the frozen Phase 5 predictions, and the maximum absolute difference.
  - If they differ, the frozen Phase 5 predictions remain A and the gate decision reports the difference.
- Continuous predictions are clipped at 0. Probabilities are clipped to [1e-9, 1 − 1e-9].

## 6. Freeze (validation only)

`reports/phase6/freeze.json` records, before the unlock:

- C vs A and B vs A on validation: losses, relative improvement and the bootstrap 95% CI;
- the D-046 precision rule for C vs A, which decides whether equivalence can be claimed;
- prediction hashes;
- the SHA-256 of the Phase 5 freeze, the config and this pre-registration.

The file is committed before the joint unlock.

## 7. Test evaluation (single joint unlock, D-052)

**Primary family P1–P4: C vs A**, one comparison per task.

| ID | Hypothesis | Task | Loss |
|---|---|---|---|
| P1 | H1 | RANGE_CONT | Pinball at τ = 0.5 (= MAE / 2) |
| P2 | H2 | GAP_CONT | Pinball at τ = 0.5 |
| P3 | H1 (event) | RANGE_EVENT | Brier |
| P4 | H2 (event) | GAP_EVENT | Brier |

**Procedure (D-016, identical to Phase 5):**

1. Compute `d_t = mean_i (L_A − L_C)` per target session (positive means news helps).
2. Run Diebold–Mariano with a Newey–West Bartlett HAC variance, lag `floor(4·(n/100)^(2/9))`, the HLN correction, and Student t with n − 1 df.
3. Compute a stationary block bootstrap 95% CI: mean block 20, 1,000 draws, seed 20261216.
4. Apply Holm across P1–P4 at α = 0.05. This family is separate from Phase 5's.
5. Run TOST at δ = 2% (D-017), only where the freeze says equivalence is attainable (D-046).
6. Verdicts: `improvement`, `worse`, `equivalent_within_delta` or `inconclusive`.

**H3 (descriptive):** the per-date relative effect on range minus the per-date relative effect on gap, `d_t / mean(L_A)` for each, over common dates, with a bootstrap 95% CI. It is not in the Holm family.

**Secondary (exploratory, labelled):**

- B vs A;
- C vs A on news-day rows only (`news_has_1 = 1`);
- per-regime (D-027 proxy, Phase 5 cut-points) and per-year slices;
- RMSE, log loss, PR-AUC, ROC-AUC;
- precision, recall and F1 at the max-F1 threshold chosen on validation (as in Phase 4);
- the share of test rows with a news day.

## 8. Entry gates (`mp6.py precheck`)

| Gate | Requirement |
|---|---|
| P6-G1 | Phase 5 frozen and committed (`reports/phase5/freeze.json`) |
| P6-G2 | News decisions recorded: D-023, D-030, D-039, D-050, D-052 |
| P6-G3 | Clean source revision |
| P6-G4 | News features present |
| P6-G5 | Pre-registration committed |
| P6-G6 | No unlock logged yet for this pre-registration (waived only by `evaluate`, which requires the logged entry) |

## 9. Outputs

| Path | Content |
|---|---|
| `data/processed/phase6_v2/predictions/<TASK>.parquet` | A, B and C predictions (gitignored) |
| `reports/phase6/fit.json`, `fit_manifest.json` | Feature lists, determinism check, row index hash, output hashes, source revision, code version |
| `reports/phase6/freeze.json` | §6 |
| `reports/phase6/test/` | `primary_P1_P4.csv`, `secondary.csv`, `test_metrics.csv`, `slices.csv`, `test_results.json` (with H3), `evaluate_manifest.json` |

**Gate (checklist):** an incremental-value report per target and per timestamp class, with negative results reported in full. Only one class is testable; the report says so.

## 10. Amendments relative to the research plan

1. **N1 only.** N2 is infeasible (D-023, D-050). N3 does not apply.
2. **Ceteris paribus.** B and C reuse A's learner. The research plan's "best-on-validation model per configuration" would need a separate search per configuration (§3).
3. **Missing coverage is null, not 0,** with explicit has-news indicators (Phase 3 rule).
4. **Activity ratio** uses the previous 20 origins (Phase 3 build), not a trailing-60 mean.
5. **No near-duplicate detection** (D-030). Duplicate groups are exact (URL or normalised title).
6. **No secondary thresholds.** The 95th-percentile and 60-session event thresholds are not run: Phase 3 builds only the q90/252 labels.
7. **One timestamp class.** The per-class report has one testable class, date-only lagged. The verified-time classes are reported as "not testable" (NO-GO).
8. **Joint unlock** with Phases 5 and 7 (D-052).
