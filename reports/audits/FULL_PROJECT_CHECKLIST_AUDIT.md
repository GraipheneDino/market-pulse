# Full MarketPulse project checklist audit

This is the all-phase inventory of 20 November 2026. The 29 November review covers Phase 0 and source-audit preparation. It adds the second news candidate for checklist item 1.02. The dated totals below describe the original inventory. [29 November review](PHASE_0_REVIEW_2026-11-29.md)

## A. Executive summary

**FAIL · 20 November 2026 · Phase 1 is not authorized.** Following the owner decisions and Phase 0 re-audit, CAT and KO have an effective roster, a single clock, selected targets and a prospective holdout. The remaining hard gate requires independent raw-to-label agreement on a permitted source. The owner reports having no market-data file or subscription.

All 328 original checkboxes were inspected, including the seven numbered milestones after Phase 9. All 82 assurance rows were assessed separately. All ten phase verdicts are FAIL under their original conditions. Later verdicts generally reflect essential work still outstanding. They are not evidence that an experiment ran and produced a negative result.

## B. Overall checklist statistics

| Status | Items |
|---|---:|
| VERIFIED | 28 |
| PARTIALLY VERIFIED | 54 |
| NOT COMPLETED | 133 |
| NOT VERIFIED | 5 |
| FAILED | 1 |
| BLOCKED | 95 |
| NOT APPLICABLE | 12 |
| **Total** | **328** |

Only VERIFIED rows receive a check. FAILED includes the numbered Phase 0 milestone, which restates a gate and is counted because it is a separate checkbox. BLOCKED denotes a missing prerequisite for a specific verification; NOT COMPLETED denotes an absent deliverable or activity. NOT APPLICABLE is scoped to the current pilot and can change. Assurance results and the cross-phase prompts do not add to the checkbox denominator.

### Evidence and command record

The 20 November owner follow-up verified eight additional Phase 0 checklist items. Eleven Phase 0 test groups and both skill-pack validations (eight skills and eight routing scenarios) passed. The execution and hashes below describe the earlier full-project inventory unless explicitly updated.

- **Inventory.** `rg --files --hidden -g '!.git' -g '!**/__pycache__/**'` and `rg --files --hidden --no-ignore -g '!.git/**'` succeeded. Read the complete [checklist](../../MarketPulse_Phase_Checklist_and_Assurance_Plan.md), [guide (G)](../../MarketPulse_Project_Guide.md), [specification (S)](../../docs/phase-0/PHASE_0_SPEC.md), [decision log (D)](../../docs/phase-0/DECISION_LOG.md), [previous gate](../../docs/phase-0/PHASE_0_AUDIT.md) and [completion audit (A)](PHASE_0_COMPLETION_AUDIT.md). Reviewed all enumerated text artifacts with `Get-Content -Raw -Encoding utf8`, including the request, scripts, [README](../../README.md), shared context, schema, example, skills, routing checks, graph metadata and ignore rules. The bytecode cache is generated material. At the original audit there were no src, operational configs, data partitions, notebooks, model releases, experiment outputs, figures or release CI tree were found.
- **Source identity.** `git status --short --branch` and `git log -1 --format=%H` both exited 1 because this working copy lacks Git metadata. Public history, release commit and history-wide secret/licensing checks are BLOCKED. `Get-FileHash MarketPulse_Phase_Checklist_and_Assurance_Plan.md` succeeded. The pre-edit SHA-256 is `268D8CF1A154F5CAA7288EB5782A9085F8DE9DAC0D1B357C902F8342BCEB913D`. The earlier audit identifies the remaining core files by digest.
- **Execution.** Inspected both Python validators before running them. `python -B scripts/check_phase0.py` passed all nine test groups, 84 links/anchors, 34 Phase 0 tables, 30 decisions, 12 findings and 15 prior gates before the checklist update. [Checker (T)](../../scripts/check_phase0.py). `python -B scripts/validate_skills.py` passed all eight skills and eight routing scenarios. [Skill validator](../../scripts/validate_skills.py). T uses synthetic fixtures and an in-memory SQLite join. It does not fetch licensed data, train models or estimate out-of-sample performance.
- **Schema (J).** T validated [draft 0.1.0](../../docs/forecast-output.schema.json) and the [saved illustrative instance](../../docs/forecast-output.example.json), including independent abstention, rejected malformed outputs and semantic boundary cases.
- **Security.** Filename-only command `rg -l --hidden --no-ignore -g '!.git/**' -g '!**/__pycache__/**' -e '-----BEGIN ([A-Z]+ |OPENSSH )?PRIVATE KEY-----' -e '(AKIA|ASIA)[A-Z0-9]{16}' -e 'gh[pousr]_[A-Za-z0-9]{36,}' -e 'github_pat_[A-Za-z0-9_]{60,}' .` returned exit 1 (no matching files before this report). The covered patterns cannot establish absence of arbitrary secrets. The scan did not emit credential values.
- **Original checklist reconciliation.** A read-only `python -B -c` byte inspection verified LF endings and no BOM before editing. After editing, both validators passed again (85 local links/anchors, all nine test groups, eight skills and eight scenarios). An independent Python recount matched all 328 original task texts and checkbox states, all 82 metric names, types and thresholds, and recovered the pre-edit SHA-256 by reversing the authorized changes. These checks concern documentation integrity.
- No provider account or market-data rights are evidenced here. No external retrieval test, paid account creation, implementation, model fit or deployment was undertaken.

## C. Requirement-by-requirement audit

IDs preserve source order within each phase. W denotes project-wide rules and R denotes the numbered immediate execution order. In Phase 0 rows, C1–C8 refer to the corrective actions in the [independent completion audit, section F](PHASE_0_COMPLETION_AUDIT.md#f-corrective-action-plan). Numeric S/D/T references are line numbers in the inspected specification, decision log and checker. “Inventory and phase evidence” refers to the actual checked artifacts and searches below.

1. Provider audit. S 229–238 and Guide §5 were inspected for the source shortlist and limitations. Inventory contains no source-access audit, dated terms dossier, sample-response bundle, usage budget or source configuration.
2. Inspected inventory and S 80–108, 127–200, 208–238. No market/news client, ingestion run, partition, raw response, canonical bar table or ingestion-quality report exists.
3. Inspected T target, calendar and threshold tests against S 202–317 and inventory. No src/marketpulse/labels or features module, registered panel, feature dictionary or production leakage audit is present.
4. Compared S 388–471 with T evaluation fixtures and inventory. The dated schedule exists. Execution, predictions and fold results are outstanding.
5. Inspected Guide §§7–8, S 388–471 and inventory. No trained market-only model, tuning log, fold predictions, artifact registry or comparison report exists.
6. Inspected Guide §§5.2, 7 and S 127–141, 434–446. No article archive, news feature table, mapped/labeled sample, news learner, matched predictions or ablation report exists.
7. Inspected S 402–431, 448–471 and inventory. No out-of-sample probability/residual panel, calibrator, interval report, drift time series or monitoring run exists.
8. Inspected J, S 31–51 and S 319–386 against inventory. The JSON example is illustrative. No dashboard, request handler, browser test, accessibility run or user-study record exists.
9. Inspected README, .gitignore, CHANGELOG, T, J and inventory. No application release, tagged commit, product demo rebuild, CI pipeline, operational log, release metrics or rollback run exists.

### Project-wide completion rules

**Project-wide completion rules**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| W.01 | Every important decision is recorded in the [Phase 0 decision log](../../docs/phase-0/DECISION_LOG.md) or the experiment log. | VERIFIED | Cross-checked D against S, the earlier red-team map and the four still-open blocker IDs. The absence of a separate experiment log is consistent with the absence of experiments. | None. |
| W.02 | Every dataset has a source, retrieval date, coverage period, schema, timezone, license/terms note, and version or snapshot identifier. | NOT APPLICABLE | No market or news dataset is present. The JSON instance is explicitly illustrative. Onboarding the first source requires provenance and rights evidence under C4. | Reassess when the stated object exists. |
| W.03 | Every feature has a written definition, input fields, lookback window, availability rule, and missing-value treatment. | NOT APPLICABLE | No implemented feature set or feature release is present. S 127–141 and 368–372 specify proposed news eligibility and required baseline inputs. Feature implementation belongs later. | Reassess when the stated object exists. |
| W.04 | Every label has a mathematical definition, target period, and threshold provenance. | VERIFIED | S 202–267 describes both proposed labels, units, session and historical threshold provenance. Actual vintage replay is covered separately by H3. | None. |
| W.05 | Every model run records code commit, configuration, data version, feature version, label version, model parameters, random seed where relevant, and evaluation period. | NOT APPLICABLE | No model run exists. No performance or run metadata could be measured. | Reassess when the stated object exists. |
| W.06 | No API keys, access tokens, brokerage credentials, or licensed raw data are committed to public Git history. | BLOCKED | The bounded working-copy scan found no matching high-confidence credential signatures. Git history, including any earlier licensed payloads, was inaccessible. See C7. | Inspect the authoritative public history if available. |
| W.07 | All results distinguish training, validation, and final test data. | NOT APPLICABLE | No experiment or train/validation/test performance results exist. S 448–457 defines how future results are partitioned. | Reassess when the stated object exists. |
| W.08 | Test-set results are not used to repeatedly select features, thresholds, models, or hyperparameters. | NOT APPLICABLE | There has been no test-period performance assessment to inspect. The written isolation rule exists. C6 is needed to establish the specific test period. | Reassess when the stated object exists. |
| W.09 | Dashboard labels make clear that outputs are risk estimates, not buy/sell recommendations or guaranteed predictions. | NOT APPLICABLE | There is no dashboard. The proposed report language and schema communicate risk and abstention. The first-release workflow excludes trade advice. | Reassess when the stated object exists. |
| W.10 | Planned functionality is never described as implemented functionality. | VERIFIED | Compared README, S, D, prior audit and inventory. The schema and fixture checker exist and the pilot, provider access, calibration evidence and execution remain explicitly provisional. | None. |

### Phase 0 — Freeze the problem specification

**Build and planning checklist**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 0.01 | Write the product objective in one paragraph: next-session risk estimation, not direction prediction or automated trading. | VERIFIED | Read the objective and scope side by side with the two schema outputs. S 5–9, 44–51 and J. A single paragraph states next-session risk and excludes directional calls, trading and advice. | None. |
| 0.02 | Define the initial user and primary user workflow (for example, reviewing a watchlist before the next US session). | VERIFIED | Owner selected manual pre-open coverage of a fixed research watchlist and adopted the per-stock report. See D, owner decisions. | None for this requirement. |
| 0.03 | Select an initial ticker universe and record the inclusion rules (liquidity, data coverage, listing status, sector representation, and reason for selection). | VERIFIED | Inspected both SEC filing covers and configs/universe.yaml. CAT and KO have stable issue IDs, portfolio entry, shared eligibility rule and individual research reasons. No liquidity or sector quota. Unknown formal sector classifications are retained. | None for this requirement. |
| 0.04 | Decide whether the first release is a fixed watchlist or a wider cross-sectional universe. | VERIFIED | Owner delegated a small prospective fixed research watchlist. The registered denominator is two from the 20 November origin. | None for this requirement. |
| 0.05 | Define the forecast origin: exact time, timezone, and whether the system runs after the regular US session close. | VERIFIED | configs/forecast.yaml selects 18:00:00 America/New_York on all regular origin sessions. The boundary is inclusive and delivery must precede the next open. T exercises equality, a late input, UTC conversion and early closes. | None for this requirement. |
| 0.06 | Define treatment of after-hours and pre-market news. | VERIFIED | Inspected the timestamp matrix and ran the publication, receipt, durability and release-boundary cases. S 127–141 and T 119. The written rule covers after-hours, pre-market, embargoed and corrected stories. A live news feed is outside this design check. | None for the rule. Validate a news feed before a news extension. |
| 0.07 | Define target-session logic using the US trading calendar, including holidays and early closes. | VERIFIED | Traced venue-local binding and ran holiday, DST, early-close, cancellation and reinstatement fixtures. S 143–190 and T 119, 147. Cross-checked the published NYSE holiday schedule. The target mapping is defined, including exceptional changes. Historical notice completeness and the selected adapter still need evidence under C3. | None for specifying the mapping. |
| 0.08 | Choose a first volatility target that the available data can genuinely support. | PARTIALLY VERIFIED | Compared range, return magnitude and volatility estimators to DATA-01 and the accession evidence in the inventory. S 202–238 and D 43–48. Relative range is a defensible candidate. Owner selection, permitted access and feed-equivalent extrema remain unverified. | C1, C4. |
| 0.09 | Write its formula, units, price fields, and limitations. Do not label absolute close-to-close return as realised volatility. | VERIFIED | Recomputed (105−100)/100 and examined the trade-filter and unit rules. S 208–229 and T 173. The draft gives high, low, USD price basis, eligible regular-session window, denominator and measurement limitations. It distinguishes return magnitude from realised volatility. | None for the written quantity. |
| 0.10 | Define `vol_event_nextday` mathematically, including its movement/volatility measure, threshold, and historical reference window. | VERIFIED | Rebuilt rank 54 with a second algorithm and compared strict exceedance and ties. S 240–267 and T 173. The event is a dimensionless binary label from the own-issue range reference. Insufficient history yields null. | None for the mathematical definition. |
| 0.11 | Specify how event thresholds are recalculated using past data only. | VERIFIED | Added target/future extremes and applied a historical revision before and at its usability boundary. S 248–254 and T 27, 173. The threshold freezes at each origin, uses only the 60 prior session keys and cannot gain a replacement observation from outside the window. | None for the recalculation rule. |
| 0.12 | Decide the initial prediction output schema and required metadata. | VERIFIED | The owner adopted the per-stock report, schema 0.1.0 and calendar exception rule. T meta-validates the schema and exercises both outputs and abstention. C5 concerns real profile resolution. | None for this requirement. |
| 0.13 | Define the main evaluation metrics before training: regression loss, event-ranking metrics, probability scores, and calibration checks. | VERIFIED | Read the loss formulas against the two forecast quantities and checked rare and single-class rules. S 388–446, 459–471 and T 311. Loss, ranking and calibration measures and aggregations are specified before training. No model metric is claimed. | None. |
| 0.14 | Define chronological train/validation/test periods and the walk-forward evaluation design. | VERIFIED | The policy binds the roster and prospective-split-2027-v1.json by digest. T recomputes 60 warm-up dates, five 40-session blocks, frozen fit instants and the terminal 18 October–13 December 2027 test. | None for this requirement. |
| 0.15 | Create a decision log and record unresolved choices rather than silently making assumptions. | VERIFIED | Enumerated and checked unique decision IDs, their status vocabulary and remediation crosswalk. D 3–96 and T 74. Thirty original IDs are preserved. Open approvals and evidence owners are visible. See the quality-target review in C. | None. |

**Audit tasks**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 0.16 | Review the target definition for ambiguity: can two developers independently calculate the same label? | PARTIALLY VERIFIED | Compared the integer cross-product rank query in D below to the Python exact-fraction fixture. S 256–317 and T 173. Two computational routes agreed on normalized prices. No permitted raw snapshot, config or independent raw-to-label replay exists. | C4. |
| 0.17 | Verify that each target uses only the intended target session and not adjacent sessions by accident. | PARTIALLY VERIFIED | Traced the session binding and compared an auction high of 105 with an extended-hours high of 130. S 208–229, 256–317 and T 147, 173. The proposed labels use only the verified target session for their outcome. The event also deliberately has a historical reference. Field-level session assignment on real prints is untested. | C3, C4. |
| 0.18 | Check that the forecast cutoff precedes every outcome used as a label. | PARTIALLY VERIFIED | Tested scheduled/actual open ordering, intervening sessions, unknown opening evidence and first-vintage delay. S 143–190, 283–296 and T 119, 147. The guard rejected an opening at the cutoff and invalidated a displaced horizon. 18:00 New York is selected. There is no actual outcome archive for an all-row timing audit. | C3, C4. |
| 0.19 | Check that the initial ticker universe does not rely on future survival or present-day index membership without documenting the bias. | VERIFIED | Checked the dated nomination basis, two distinct issues and approval knowledge before the first cutoff. No historical index, future coverage or outcome filter enters the fixed research roster. No pre-inception or representative-market claim. | None for this requirement. |
| 0.20 | Review whether the selected volatility measure aligns with the product's stated purpose. | VERIFIED | Owner adopted regular-session range conditional on an observable traded range. A same-endpoint round trip produces positive range, while a pure overnight gap contributes nothing. This matches the agreed intraday risk question. | None for this requirement. |
| 0.21 | Confirm that all headline metrics are suitable for the task; accuracy alone is not accepted for a rare event target. | VERIFIED | Matched expected range to squared loss and binary probability to Brier, then inspected paired ranking and calibration and denominator rules. S 402–446, 459–471. RMSE is in range units. Log loss, AP/ROC-AUC, reliability and prevalence accompany Brier. Single-class discrimination is unavailable. Accuracy is excluded as sole headline. | None. |
| 0.22 | Conduct a scope review: defer advanced NLP, deployment infrastructure, and research extensions until a market-only baseline exists. | VERIFIED | Compared the scope exclusions to the full checkout inventory, README and guide roadmap. S 44–61 and G §13. Advanced NLP, deployment and research extensions are deferred. The available Python scripts are validators and fixture checks. No implementation, training result or deployment was found. | None. |

### Phase 1 — Data-provider and source feasibility audit

**Build and planning checklist**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 1.01 | List at least two candidate market-data sources where practical. | VERIFIED | S 229–238 names and compares Alpaca historical bars and the FNSPID OHLC archive. This is a shortlist requirement. | None for listing candidates. |
| 1.02 | List at least two candidate financial-news sources or datasets where practical. | PARTIALLY VERIFIED | Guide §§5.2–5.4 explicitly identifies FNSPID for news. No documented second news candidate comparison was located. | Name the second news source or justify the practicality exception. |
| 1.03 | Evaluate FNSPID as a possible prototyping/benchmark dataset rather than assuming it is suitable for production. | VERIFIED | Compared Guide §5.4 with S 229–238 and DATA-01. They assess FNSPID’s candidate research use, daily-field limitations, missing historical availability and unverified rights. | None for this preliminary assessment. Access and licensing remain open. |
| 1.04 | Test provider account creation and API access from Indonesia. | BLOCKED | Inventory and phase evidence 1. No permitted API receipt, legal-use decision, response schema or coverage sample from the intended environment. | Obtain approved access, scope and a permitted sample, then record the requested provider-specific test. |
| 1.05 | Check data API eligibility separately from brokerage account eligibility. | PARTIALLY VERIFIED | Guide §5.3 separates data API access from brokerage eligibility. No provider access or end-to-end run verifies the distinction for this project. | Verify both eligibility conditions on the intended service and record the result. |
| 1.06 | Verify that the core pipeline does not require a funded brokerage account or trading permission. | PARTIALLY VERIFIED | Guide §5.3 separates data API access from brokerage eligibility. No provider access or end-to-end run verifies the distinction for this project. | Verify both eligibility conditions on the intended service and record the result. |
| 1.07 | Read current API terms, rate limits, data retention terms, redistribution rules, and permitted ML/model-training use. | NOT COMPLETED | Inventory and phase evidence 1. No permitted API receipt, legal-use decision, response schema or coverage sample from the intended environment. | Archive dated clauses for all five permitted-use questions. |
| 1.08 | Check whether the provider exposes original publication timestamps, not just calendar dates. | NOT VERIFIED | S 127–141 and 229–238 describe required timestamp evidence and outstanding rights. No provider-specific evidence resolves this requirement. | Retain the corresponding provider field semantics or dated terms review. |
| 1.09 | Check whether timestamps include timezone information or require a documented timezone assumption. | NOT VERIFIED | S 127–141 and 229–238 describe required timestamp evidence and outstanding rights. No provider-specific evidence resolves this requirement. | Retain the corresponding provider field semantics or dated terms review. |
| 1.10 | Inspect market-data adjustment policy for splits, dividends, symbol changes, and delisted securities. | PARTIALLY VERIFIED | S 208–238 reviews provider-documented adjustment, aggregation and revision semantics. The retained corpus contains no complete source dossier or as-of sample. | Complete the source-specific checks against permitted records and terms. |
| 1.11 | Check historical coverage for the intended ticker universe and period. | BLOCKED | Inventory and phase evidence 1. No permitted API receipt, legal-use decision, response schema or coverage sample from the intended environment. | Obtain approved access, scope and a permitted sample, then record the requested provider-specific test. |
| 1.12 | Check whether historical data is revised and whether point-in-time snapshots are available. | PARTIALLY VERIFIED | S 208–238 reviews provider-documented adjustment, aggregation and revision semantics. The retained corpus contains no complete source dossier or as-of sample. | Complete the source-specific checks against permitted records and terms. |
| 1.13 | Estimate requests/day, records/day, storage size, and likely monthly costs. | NOT COMPLETED | Inventory and phase evidence 1. No usage model, budget, rate-limit test log or named primary/fallback assignment. | Save a workload × unit-price estimate for the pilot. |
| 1.14 | Record free-tier limits and the failure plan if a free tier changes. | NOT COMPLETED | Inventory and phase evidence 1. No usage model, budget, rate-limit test log or named primary/fallback assignment. | Record the dated free-tier caps and a contingency per source. |
| 1.15 | Test API latency, pagination, rate-limit responses, and recovery from temporary failures. | BLOCKED | Inventory and phase evidence 1. No usage model, budget, rate-limit test log or named primary/fallback assignment. | Obtain approved access, scope and a permitted sample, then record the requested provider-specific test. |
| 1.16 | Choose the primary and fallback source for each data family. | NOT COMPLETED | Inventory and phase evidence 1. No usage model, budget, rate-limit test log or named primary/fallback assignment. | Name primary and fallback providers per family. |
| 1.17 | Save sample responses and schemas where licensing permits; otherwise save schema metadata and retrieval instructions. | BLOCKED | Inventory and phase evidence 1. No accredited project retrieval, source entitlement or per-provider evidence bundle. | Obtain approved access, scope and a permitted sample, then record the requested provider-specific test. |

**Audit tasks**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 1.18 | Perform a written source-by-source review of coverage, access, timestamp quality, cost, and licensing. | PARTIALLY VERIFIED | S 208–238 reviews provider-documented adjustment, aggregation and revision semantics. The retained corpus contains no complete source dossier or as-of sample. | Complete the source-specific checks against permitted records and terms. |
| 1.19 | Verify the provider's legal terms directly rather than relying on a third-party summary. | NOT VERIFIED | S 127–141 and 229–238 describe required timestamp evidence and outstanding rights. No provider-specific evidence resolves this requirement. | Retain the corresponding provider field semantics or dated terms review. |
| 1.20 | Confirm that local storage and derived-feature storage are permitted. | NOT VERIFIED | S 127–141 and 229–238 describe required timestamp evidence and outstanding rights. No provider-specific evidence resolves this requirement. | Retain the corresponding provider field semantics or dated terms review. |
| 1.21 | Confirm whether article text can be stored or only transiently processed. | NOT VERIFIED | S 127–141 and 229–238 describe required timestamp evidence and outstanding rights. No provider-specific evidence resolves this requirement. | Retain the corresponding provider field semantics or dated terms review. |
| 1.22 | Check that source timestamps can support the chosen forecast cutoff. | BLOCKED | Inventory and phase evidence 1. No accredited project retrieval, source entitlement or per-provider evidence bundle. | Obtain approved access, scope and a permitted sample, then record the requested provider-specific test. |
| 1.23 | Verify that the fallback source has compatible symbols, units, and timestamp semantics. | BLOCKED | Inventory and phase evidence 1. No accredited project retrieval, source entitlement or per-provider evidence bundle. | Obtain approved access, scope and a permitted sample, then record the requested provider-specific test. |
| 1.24 | Run a small retrieval test from the actual development environment in Indonesia. | BLOCKED | Inventory and phase evidence 1. No accredited project retrieval, source entitlement or per-provider evidence bundle. | Obtain approved access, scope and a permitted sample, then record the requested provider-specific test. |
| 1.25 | Confirm that API credentials can be stored outside source control. | PARTIALLY VERIFIED | .gitignore covers .env, private keys and credentials directories. Git history and an operational client configuration are unavailable. | Verify loading a dummy credential from outside the source tree and review history. |
| 1.26 | Record limitations that cannot be fixed (for example, a news dataset with date-only timestamps). | VERIFIED | S 229–238 explicitly records that daily OHLC cannot reconstruct the sampled intraday path or establish historical receipt time. | None for recording these limitations. |

### Phase 2 — Data ingestion, storage, and quality controls

**Market data**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 2.01 | Implement a provider client with configuration-driven symbols, date range, and frequency. | NOT COMPLETED | Inventory and phase evidence 2. No source client, raw market snapshot, normalized bars or venue-session store. | Show a parameterized request for two symbols/date spans. |
| 2.02 | Add pagination and rate-limit handling. | NOT COMPLETED | Inventory and phase evidence 2. No source client, raw market snapshot, normalized bars or venue-session store. | Exercise a multi-page response and a rate limit. |
| 2.03 | Add retry logic with backoff for transient errors; do not endlessly retry invalid requests. | NOT COMPLETED | Inventory and phase evidence 2. No source client, raw market snapshot, normalized bars or venue-session store. | Exercise transient and invalid requests; inspect retry bounds. |
| 2.04 | Preserve the original provider response or a permitted immutable raw snapshot. | NOT COMPLETED | Inventory and phase evidence 2. No source client, raw market snapshot, normalized bars or venue-session store. | Resolve a stored response hash and retention permission. |
| 2.05 | Normalize schema into canonical field names and numeric types. | NOT COMPLETED | Inventory and phase evidence 2. No source client, raw market snapshot, normalized bars or venue-session store. | Validate a canonical record against a raw response. |
| 2.06 | Preserve source timestamp, normalized UTC timestamp, ticker, provider, retrieval timestamp, and raw record identifier where available. | NOT COMPLETED | Inventory and phase evidence 2. No source client, raw market snapshot, normalized bars or venue-session store. | Trace a row through source, UTC and retrieval times. |
| 2.07 | Normalize ticker symbols and document symbol mapping rules. | PARTIALLY VERIFIED | S 80–108, 143–200 and 208–238 document issue/adjustment, session, time and replay conventions. No implemented ingestion or per-record trace was found. | Demonstrate the stated convention on permitted ingested records. |
| 2.08 | Record split/dividend adjustment fields and adjustment status. | PARTIALLY VERIFIED | S 80–108, 143–200 and 208–238 document issue/adjustment, session, time and replay conventions. No implemented ingestion or per-record trace was found. | Demonstrate the stated convention on permitted ingested records. |
| 2.09 | Store market sessions against an authoritative US exchange trading calendar. | PARTIALLY VERIFIED | S 80–108, 143–200 and 208–238 document issue/adjustment, session, time and replay conventions. No implemented ingestion or per-record trace was found. | Demonstrate the stated convention on permitted ingested records. |

**Financial news**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 2.10 | Implement a news ingestion or dataset-loading process. | NOT COMPLETED | Inventory and phase evidence 2. No article loader, version table, duplicate cluster or mapping/rejection log. | Load a permitted news sample with a reproducible command. |
| 2.11 | Preserve article ID, headline, summary/body where permitted, source, URL where permitted, published timestamp, ingestion timestamp, and entity/ticker mapping. | NOT COMPLETED | Inventory and phase evidence 2. No article loader, version table, duplicate cluster or mapping/rejection log. | Trace the stored fields of one original and one corrected story. |
| 2.12 | Convert usable timestamps to UTC while preserving original timestamp and timezone interpretation. | PARTIALLY VERIFIED | S 80–108, 143–200 and 208–238 document issue/adjustment, session, time and replay conventions. No implemented ingestion or per-record trace was found. | Demonstrate the stated convention on permitted ingested records. |
| 2.13 | Deduplicate exact duplicate article IDs and URLs. | NOT COMPLETED | Inventory and phase evidence 2. No article loader, version table, duplicate cluster or mapping/rejection log. | Replay duplicate ID and duplicate URL cases. |
| 2.14 | Add a near-duplicate detection report for syndicated/reposted content. | NOT COMPLETED | Inventory and phase evidence 2. No article loader, version table, duplicate cluster or mapping/rejection log. | Save a manually reviewed near-duplicate cluster report. |
| 2.15 | Store raw text only when permitted; otherwise store allowed metadata and derived fields. | NOT COMPLETED | Inventory and phase evidence 2. No article loader, version table, duplicate cluster or mapping/rejection log. | Compare stored columns with the approved text-storage terms. |
| 2.16 | Record articles that could not be timestamped or mapped, rather than silently dropping them. | NOT COMPLETED | Inventory and phase evidence 2. No article loader, version table, duplicate cluster or mapping/rejection log. | Reconcile excluded records with the rejection log. |

**Storage and run management**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 2.17 | Separate raw, interim, and processed datasets. | NOT COMPLETED | Inventory and phase evidence 2. No source partitions, repeatable dataset build, execution manifest or run log. | List separately versioned raw, interim and processed partitions. |
| 2.18 | Use deterministic file naming and partitioning (for example, by source, ticker, and date). | NOT COMPLETED | Inventory and phase evidence 2. No source partitions, repeatable dataset build, execution manifest or run log. | Build the same request twice and compare partition paths. |
| 2.19 | Use Parquet or another documented columnar format for tabular history where appropriate. | NOT COMPLETED | Inventory and phase evidence 2. No source partitions, repeatable dataset build, execution manifest or run log. | Document and inspect the persisted history format. |
| 2.20 | Add a data manifest with source, request parameters, row counts, date coverage, schema version, and retrieval time. | NOT COMPLETED | Inventory and phase evidence 2. No source partitions, repeatable dataset build, execution manifest or run log. | Resolve request, count, span, schema and retrieval time for one partition. |
| 2.21 | Add structured logs for successful, partial, and failed ingestion runs. | NOT COMPLETED | Inventory and phase evidence 2. No source partitions, repeatable dataset build, execution manifest or run log. | Run success, partial and failure cases and inspect structured logs. |
| 2.22 | Ensure repeated ingestion does not multiply duplicate rows. | NOT COMPLETED | Inventory and phase evidence 2. No source partitions, repeatable dataset build, execution manifest or run log. | Reinsert an identical batch and compare canonical row counts. |
| 2.23 | Document how to rebuild processed data from permitted raw snapshots. | PARTIALLY VERIFIED | S 80–108, 143–200 and 208–238 document issue/adjustment, session, time and replay conventions. No implemented ingestion or per-record trace was found. | Demonstrate the stated convention on permitted ingested records. |
| 2.24 | Keep large/licensed data outside public Git. | BLOCKED | .gitignore excludes common raw-data paths. The working-copy inventory has no licensed dataset and git log cannot access public history. | Inspect the authoritative repository and history. |

**Audit tasks**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 2.25 | Check schema validity and data types after every ingestion run. | BLOCKED | Inventory and phase evidence 2. No canonical records, provider comparison or idempotency/failure replay on which to run this check. | Validate a complete run and quantify rejected records. |
| 2.26 | Check duplicate keys at the intended grain (ticker-session for daily bars; article ID or canonical article key for news). | BLOCKED | Inventory and phase evidence 2. No canonical records, provider comparison or idempotency/failure replay on which to run this check. | Group by the declared keys and reconcile duplicates. |
| 2.27 | Check missing dates against the exchange calendar, not against calendar days. | BLOCKED | Inventory and phase evidence 2. No canonical records, provider comparison or idempotency/failure replay on which to run this check. | Anti-join observations to scheduled issue sessions and explain gaps. |
| 2.28 | Check OHLC consistency: `low <= min(open, close) <= max(open, close) <= high` for valid regular-session bars. | BLOCKED | Inventory and phase evidence 2. No canonical records, provider comparison or idempotency/failure replay on which to run this check. | Check OHLC inequalities across accepted rows and rejection records. |
| 2.29 | Check non-negative volume and plausible numeric ranges; flag rather than automatically delete suspicious outliers. | BLOCKED | Inventory and phase evidence 2. No canonical records, provider comparison or idempotency/failure replay on which to run this check. | Audit volume and inspect flagged extremes with their source records. |
| 2.30 | Inspect split/dividend periods for discontinuities and adjustment consistency. | BLOCKED | Inventory and phase evidence 2. No canonical records, provider comparison or idempotency/failure replay on which to run this check. | Compare records immediately before and after a known action. |
| 2.31 | Check publication timestamps are not accidentally replaced by ingestion timestamps. | BLOCKED | Inventory and phase evidence 2. No canonical records, provider comparison or idempotency/failure replay on which to run this check. | Trace publication and receipt through a correction or late story. |
| 2.32 | Check timezone conversion around US daylight-saving transitions. | PARTIALLY VERIFIED | T::test_calendar_news_and_vintage and test_reinstated_cancelled_and_unverified_horizons passed. Calendar inputs are synthetic. | Repeat on the phase implementation and dated venue notices. |
| 2.33 | Check ticker mapping coverage and unknown symbols. | BLOCKED | Inventory and phase evidence 2. No canonical records, provider comparison or idempotency/failure replay on which to run this check. | Report mapped and unknown symbols separately. |
| 2.34 | Compare a sample of stored records with provider responses. | BLOCKED | Inventory and phase evidence 2. No canonical records, provider comparison or idempotency/failure replay on which to run this check. | Join a stored sample back to permitted provider responses. |
| 2.35 | Run ingestion twice and compare canonical outputs for idempotency. | BLOCKED | Inventory and phase evidence 2. No canonical records, provider comparison or idempotency/failure replay on which to run this check. | Repeat an identical request and diff checksums and counts. |
| 2.36 | Test partial API failure and recovery without corrupting the completed partitions. | BLOCKED | Inventory and phase evidence 2. No canonical records, provider comparison or idempotency/failure replay on which to run this check. | Interrupt a multi-part request and verify recovery. |
| 2.37 | Review logs for errors, unhandled warnings, and silent record drops. | BLOCKED | Inventory and phase evidence 2. No ingestion logs to inspect. | Reconcile errors, warnings and drops to final row counts. |

### Phase 3 — Define labels, build features, and prove leakage safety

**Labels**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 3.01 | Implement the selected next-day volatility target from the written formula. | PARTIALLY VERIFIED | T::test_target_and_revision_fixtures and calendar tests passed against S 202–317. These fixtures do not produce a registered issue-session label panel. | Reproduce the rule in the label pipeline and retain the origin and vintage evidence. |
| 3.02 | Implement `vol_event_nextday` using the documented event measure and threshold. | PARTIALLY VERIFIED | T::test_target_and_revision_fixtures and calendar tests passed against S 202–317. These fixtures do not produce a registered issue-session label panel. | Reproduce the rule in the label pipeline and retain the origin and vintage evidence. |
| 3.03 | Version the label logic and store the exact threshold/reference window for each label. | PARTIALLY VERIFIED | T::test_target_and_revision_fixtures and calendar tests passed against S 202–317. These fixtures do not produce a registered issue-session label panel. | Reproduce the rule in the label pipeline and retain the origin and vintage evidence. |
| 3.04 | Use historical-only rolling or expanding thresholds; never compute thresholds over the full dataset before splitting. | PARTIALLY VERIFIED | T::test_target_and_revision_fixtures and calendar tests passed against S 202–317. These fixtures do not produce a registered issue-session label panel. | Reproduce the rule in the label pipeline and retain the origin and vintage evidence. |
| 3.05 | Exclude sessions whose targets cannot be observed reliably and record why they are excluded. | PARTIALLY VERIFIED | T::test_target_and_revision_fixtures and calendar tests passed against S 202–317. These fixtures do not produce a registered issue-session label panel. | Reproduce the rule in the label pipeline and retain the origin and vintage evidence. |
| 3.06 | Make trading-session alignment explicit for weekends, holidays, and early closes. | PARTIALLY VERIFIED | T::test_target_and_revision_fixtures and calendar tests passed against S 202–317. These fixtures do not produce a registered issue-session label panel. | Reproduce the rule in the label pipeline and retain the origin and vintage evidence. |

**Market features**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 3.07 | Create lagged returns over selected windows. | NOT COMPLETED | Inventory and phase evidence 3. No feature columns, registered lookbacks or issue-session feature panel. | Independently recompute a lagged return at a known origin. |
| 3.08 | Create rolling volatility features over selected windows. | NOT COMPLETED | Inventory and phase evidence 3. No feature columns, registered lookbacks or issue-session feature panel. | Recompute each trailing window with only prior bars. |
| 3.09 | Create EWMA volatility features if useful and document decay parameters. | NOT COMPLETED | Inventory and phase evidence 3. No feature columns, registered lookbacks or issue-session feature panel. | If selected, reproduce EWMA with the registered decay. |
| 3.10 | Create lagged high-low range features where valid. | NOT COMPLETED | Inventory and phase evidence 3. No feature columns, registered lookbacks or issue-session feature panel. | Check high/low lags on a hand-calculated prior session. |
| 3.11 | Create volume level/change/relative-volume features where coverage supports them. | NOT COMPLETED | Inventory and phase evidence 3. No feature columns, registered lookbacks or issue-session feature panel. | Recompute volume features on a verified history window. |
| 3.12 | Create gap features only where the relevant open/previous-close fields are available. | NOT COMPLETED | Inventory and phase evidence 3. No feature columns, registered lookbacks or issue-session feature panel. | Check the overnight gap uses a valid prior close and eligible open. |
| 3.13 | Add market/sector context only if it can be aligned point-in-time. | NOT COMPLETED | Inventory and phase evidence 3. No feature columns, registered lookbacks or issue-session feature panel. | Trace market/sector inputs to their as-of membership and time. |
| 3.14 | Ensure rolling operations are shifted correctly so the target session is not included. | NOT COMPLETED | Inventory and phase evidence 3. No feature columns, registered lookbacks or issue-session feature panel. | Perturb the target bar and verify rolling features are unchanged. |

**Feature pipeline**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 3.15 | Build the feature set with deterministic code in `src/`, not only in a notebook. | NOT COMPLETED | Inventory and phase evidence 3. No src feature build, fitted transform, feature registry or persisted feature lineage. | Rebuild the feature table twice from the same inputs. |
| 3.16 | Create a feature registry/data dictionary with formula, units, window, source columns, availability time, and null treatment. | NOT COMPLETED | Inventory and phase evidence 3. No src feature build, fitted transform, feature registry or persisted feature lineage. | Inspect each field entry for unit, lookback, availability and null rule. |
| 3.17 | Apply imputation/scaling/encoding inside the training pipeline so they are fit on training data only. | NOT COMPLETED | Inventory and phase evidence 3. No src feature build, fitted transform, feature registry or persisted feature lineage. | Audit fit keys of every fold transform. |
| 3.18 | Add explicit missingness indicators if missingness itself may carry information. | NOT COMPLETED | Inventory and phase evidence 3. No src feature build, fitted transform, feature registry or persisted feature lineage. | Compare known zero, missing and imputed cases. |
| 3.19 | Exclude identifiers or proxies that reveal the future target unintentionally. | NOT COMPLETED | Inventory and phase evidence 3. No src feature build, fitted transform, feature registry or persisted feature lineage. | Inspect suspicious predictors and run a forbidden-column check. |
| 3.20 | Save a versioned feature dataset or enough lineage to regenerate it exactly. | NOT COMPLETED | Inventory and phase evidence 3. No src feature build, fitted transform, feature registry or persisted feature lineage. | Resolve a stored feature version to all source manifests. |
| 3.21 | Build a small hand-calculated fixture to validate feature values. | NOT COMPLETED | Inventory and phase evidence 3. No src feature build, fitted transform, feature registry or persisted feature lineage. | Compare generated features with a hand-computed fixture. |

**Audit tasks**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 3.22 | Run a point-in-time audit: for every feature value, verify its latest input availability time is at or before forecast origin. | BLOCKED | Inventory and phase evidence 3. No materialized features/labels, origin manifests or transform fit logs on which to verify this property. | Count input usability timestamps later than each origin. |
| 3.23 | Verify that next-session high, low, close, adjusted close, and volume are not in the predictor features for that session's forecast. | BLOCKED | Inventory and phase evidence 3. No materialized features/labels, origin manifests or transform fit logs on which to verify this property. | Inspect feature columns and source joins for target-session fields. |
| 3.24 | Verify news with publication time after cutoff is excluded from that forecast. | PARTIALLY VERIFIED | T::test_calendar_news_and_vintage passed for publication, usability and late corrections. There is no actual news feature join. | Check a versioned article corpus and its as-of forecast joins. |
| 3.25 | Verify after-hours news policy is consistently applied. | PARTIALLY VERIFIED | T::test_calendar_news_and_vintage passed for publication, usability and late corrections. There is no actual news feature join. | Check a versioned article corpus and its as-of forecast joins. |
| 3.26 | Verify every rolling feature uses only prior observations and the expected window length. | BLOCKED | Inventory and phase evidence 3. No materialized features/labels, origin manifests or transform fit logs on which to verify this property. | Reconcile the source session keys of every rolling feature. |
| 3.27 | Verify event thresholds use only historical labels/outcomes available before the forecast origin. | PARTIALLY VERIFIED | T::test_target_and_revision_fixtures and calendar tests passed against S 202–317. These fixtures do not produce a registered issue-session label panel. | Reproduce the rule in the label pipeline and retain the origin and vintage evidence. |
| 3.28 | Verify scalers, imputers, encoders, feature selectors, and calibration transforms are fitted on training/validation data only, as appropriate. | BLOCKED | Inventory and phase evidence 3. No materialized features/labels, origin manifests or transform fit logs on which to verify this property. | Check training keys of scalers, encoders and calibrators. |
| 3.29 | Verify no random row split is used for time-dependent performance estimation. | BLOCKED | Inventory and phase evidence 3. No materialized features/labels, origin manifests or transform fit logs on which to verify this property. | Inspect split assignments and time ordering across all tickers. |
| 3.30 | Test daylight-saving transitions and non-trading-day alignment. | PARTIALLY VERIFIED | T::test_calendar_news_and_vintage and test_reinstated_cancelled_and_unverified_horizons passed. Calendar inputs are synthetic. | Repeat on the phase implementation and dated venue notices. |
| 3.31 | Check label prevalence by ticker and time period. | BLOCKED | Inventory and phase evidence 3. No materialized features/labels, origin manifests or transform fit logs on which to verify this property. | Tabulate positives and denominators by ticker and period. |
| 3.32 | Inspect feature distributions and missingness by ticker and year. | BLOCKED | Inventory and phase evidence 3. No materialized features/labels, origin manifests or transform fit logs on which to verify this property. | Profile feature distributions, nulls and outliers by issue and year. |
| 3.33 | Confirm all rows have a valid forecast origin and target session. | BLOCKED | Inventory and phase evidence 3. No materialized features/labels, origin manifests or transform fit logs on which to verify this property. | Validate origin, calendar binding and target on every row. |
| 3.34 | Review any feature whose meaning is ambiguous or whose source update time is unknown. | BLOCKED | Inventory and phase evidence 3. No materialized features/labels, origin manifests or transform fit logs on which to verify this property. | Review dictionary entries against source timestamp semantics. |

### Phase 4 — Establish the benchmark and evaluation harness

**Build and planning checklist**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 4.01 | Implement a chronological train/validation/final-test split. | PARTIALLY VERIFIED | S 434–457 and T::test_evaluation_fixtures supply block and comparator arithmetic. The prospective split is dated. No runnable fold evaluator was located. | Run on a registered dated trial and save fold-level evidence. |
| 4.02 | Keep observations from the same forecast date in the same split when the evaluation design requires date-level isolation across tickers. | PARTIALLY VERIFIED | S 434–457 and T::test_evaluation_fixtures supply block and comparator arithmetic. The prospective split is dated. No runnable fold evaluator was located. | Run on a registered dated trial and save fold-level evidence. |
| 4.03 | Ensure the final test period is untouched during model and feature selection. | NOT COMPLETED | Inventory and phase evidence 4. The prospective date manifest exists. No runnable evaluator or access record exists. | Deliver the stated task and retain the phase evidence identified in §H. |
| 4.04 | Add an expanding-window or rolling walk-forward evaluation loop. | PARTIALLY VERIFIED | S 434–457 and T::test_evaluation_fixtures supply block and comparator arithmetic. The prospective split is dated. No runnable fold evaluator was located. | Run on a registered dated trial and save fold-level evidence. |
| 4.05 | Document any embargo/gap between folds needed to prevent overlapping label windows or information bleed. | VERIFIED | Read S 448–457 steps 4–5. It specifies actual target overlap and maturity-based purging, and explains why shared trailing history alone needs no fixed 60-day embargo. | None for documenting the gap policy. |
| 4.06 | Implement a volatility persistence baseline (for example, recent historical volatility carried forward). | NOT COMPLETED | Inventory and phase evidence 4. No saved baseline computation or metric implementation on the project target. | Compare persistence outputs with the prior session on saved forecast keys. |
| 4.07 | Implement a simple rolling/EWMA baseline if it is meaningfully distinct from persistence. | NOT COMPLETED | Inventory and phase evidence 4. No saved baseline computation or metric implementation on the project target. | Independently reproduce the rolling or EWMA comparator if selected. |
| 4.08 | Implement a simple event-frequency baseline for probability prediction. | PARTIALLY VERIFIED | S 434–457 and T::test_evaluation_fixtures supply block and comparator arithmetic. The prospective split is dated. No runnable fold evaluator was located. | Run on a registered dated trial and save fold-level evidence. |
| 4.09 | Consider GARCH(1,1) as a statistical comparator only after the target and return definitions are stable. | BLOCKED | Guide §7 discusses statistical comparators. The target and return definitions required by this conditional task remain unapproved. | Reconsider GARCH after target adoption. |
| 4.10 | Implement regression metrics: MAE, RMSE, and QLIKE where the target/forecast combination makes QLIKE appropriate. | NOT COMPLETED | Inventory and phase evidence 4. No saved baseline computation or metric implementation on the project target. | Score known errors and zero-range edge cases by hand. |
| 4.11 | Implement classification metrics: PR-AUC, ROC-AUC, Brier score, log loss, precision, recall, and confusion matrix at clearly defined thresholds. | NOT COMPLETED | Inventory and phase evidence 4. No saved baseline computation or metric implementation on the project target. | Verify PR ties, impossible log scores, one-class folds and alert denominators. |
| 4.12 | Add ranking metrics if product value depends on finding the riskiest names in a watchlist. | NOT COMPLETED | Inventory and phase evidence 4. No saved baseline computation or metric implementation on the project target. | Compare a tied within-date ranking with expected positions and hits. |
| 4.13 | Save fold-level and aggregate results, not just one overall number. | NOT COMPLETED | Inventory and phase evidence 4. No fold prediction file, plot, scored baseline or evaluation run log. | Reconcile fold files with the pooled table. |
| 4.14 | Add confidence intervals or paired comparisons for key metric differences where feasible. | NOT COMPLETED | Inventory and phase evidence 4. No fold prediction file, plot, scored baseline or evaluation run log. | Reproduce a paired date-block difference and interval. |
| 4.15 | Create standard plots: forecast vs actual, residual distribution, risk ranking, precision-recall curve, and reliability plot for baseline probabilities. | NOT COMPLETED | Inventory and phase evidence 4. No fold prediction file, plot, scored baseline or evaluation run log. | Rebuild each requested plot from saved fold predictions. |

**Audit tasks**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 4.16 | Verify date boundaries and ensure the final test period is not used in tuning. | BLOCKED | Inventory and phase evidence 4. No fold prediction file, plot, scored baseline or evaluation run log. | Review split boundaries alongside the trial lock/access log. |
| 4.17 | Verify each fold trains strictly before its validation/test period. | PARTIALLY VERIFIED | S 434–457 and T::test_evaluation_fixtures supply block and comparator arithmetic. The prospective split is dated. No runnable fold evaluator was located. | Run on a registered dated trial and save fold-level evidence. |
| 4.18 | Verify no ticker-date pair appears in more than one split. | BLOCKED | Inventory and phase evidence 4. No fold prediction file, plot, scored baseline or evaluation run log. | Intersect all incompatible fold memberships by issue/date. |
| 4.19 | Verify model baselines use no future data and are calculated with the same target and sample as candidate models. | BLOCKED | Inventory and phase evidence 4. No fold prediction file, plot, scored baseline or evaluation run log. | Verify the benchmark and candidate use the same origin/outcome keys. |
| 4.20 | Verify metrics are calculated at the intended unit (ticker-session) and aggregated transparently. | BLOCKED | Inventory and phase evidence 4. No fold prediction file, plot, scored baseline or evaluation run log. | Recompute date and row aggregation on a small panel. |
| 4.21 | Check that QLIKE is not applied to an incompatible target or invalid/non-positive variance forecast without an explicit treatment. | PARTIALLY VERIFIED | S 402–414 explicitly excludes QLIKE for fractional range. No evaluation output exists to audit for accidental use. | Check the implemented metric configuration and report. |
| 4.22 | Compare event metrics with the base event prevalence. | BLOCKED | Inventory and phase evidence 4. No fold prediction file, plot, scored baseline or evaluation run log. | Compare scores with prevalence on the same scored set. |
| 4.23 | Inspect per-fold and per-regime performance; do not rely only on a pooled score. | BLOCKED | Inventory and phase evidence 4. No fold prediction file, plot, scored baseline or evaluation run log. | Inspect date-ordered per-fold and per-regime summaries. |
| 4.24 | Verify confidence intervals use an approach appropriate for serial/cross-sectional dependence (for example, block or date-cluster resampling rather than naive independent-row resampling). | BLOCKED | Inventory and phase evidence 4. No fold prediction file, plot, scored baseline or evaluation run log. | Verify resampling retains all issues belonging to a date block. |
| 4.25 | Confirm the test set is not repeatedly consulted during experimentation. | BLOCKED | Inventory and phase evidence 4. No fold prediction file, plot, scored baseline or evaluation run log. | Inspect test access and experiment chronology. |

### Phase 5 — Train and evaluate market-only ML models

**Build and planning checklist**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 5.01 | Start with a regularised linear regression model for volatility. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Save a reproducible regularized linear fit and predictions. |
| 5.02 | Start with logistic regression for unusual-event probability. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Save a reproducible logistic fit and probabilities. |
| 5.03 | Establish a pipeline that performs imputation, scaling, and feature processing inside each training fold. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Inspect fitted transforms and training keys per fold. |
| 5.04 | Add a tree-based model such as Random Forest or gradient boosting only after the linear models are measured. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Compare the proposed tree with measured linear baselines. |
| 5.05 | Keep one feature set intentionally small and interpretable. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Register the small feature set and report its size. |
| 5.06 | Define a limited hyperparameter search space before tuning. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Archive the search space before trial outcomes are inspected. |
| 5.07 | Tune only on training/validation folds, never the final test. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Review tuning trials and their validation dates. |
| 5.08 | Record model parameters, feature set, seed, and code/data/label versions. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Resolve run IDs to versions, parameters and seed. |
| 5.09 | Compare all candidates with the same folds and baseline predictions. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Verify equal scoring keys and folds across candidates. |
| 5.10 | Perform ablations on major market feature groups (returns, volatility, volume, range, market context). | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Save matched feature-family ablations. |
| 5.11 | Review feature importance or coefficients for plausibility and stability; do not treat importance as causation. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Inspect coefficient/importance stability across folds. |
| 5.12 | Save model artifacts and a reproducible prediction file for each fold. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Reload fold artifacts and reproduce prediction hashes. |
| 5.13 | Decide whether a model is promoted, retained as an experiment, or rejected. | NOT COMPLETED | Inventory and phase evidence 5. No training pipeline, fitted estimator, hyperparameter trials or fold predictions. | Record the promotion decision against predeclared criteria. |

**Audit tasks**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 5.14 | Verify cross-validation and all preprocessing are time-aware. | BLOCKED | Inventory and phase evidence 5. No matched model and benchmark predictions, fit metadata or out-of-sample losses to audit. | Inspect fold fit and transform timestamps. |
| 5.15 | Verify hyperparameter selection does not use final test labels or metrics. | BLOCKED | Inventory and phase evidence 5. No matched model and benchmark predictions, fit metadata or out-of-sample losses to audit. | Audit model-selection inputs against test access records. |
| 5.16 | Check for leakage through ticker identity, date identifiers, or features that encode future sample availability. | BLOCKED | Inventory and phase evidence 5. No matched model and benchmark predictions, fit metadata or out-of-sample losses to audit. | Test suspicious columns and selection effects. |
| 5.17 | Compare model predictions with baseline predictions on identical test observations. | BLOCKED | Inventory and phase evidence 5. No matched model and benchmark predictions, fit metadata or out-of-sample losses to audit. | Join candidate and benchmark outputs to identical labels. |
| 5.18 | Inspect performance by ticker, year/quarter, and high-/low-volatility regime. | BLOCKED | Inventory and phase evidence 5. No matched model and benchmark predictions, fit metadata or out-of-sample losses to audit. | Score matched results by issue, quarter and regime. |
| 5.19 | Inspect extreme residuals and false negatives on large-movement days. | BLOCKED | Inventory and phase evidence 5. No matched model and benchmark predictions, fit metadata or out-of-sample losses to audit. | Inspect the largest losses and missed events. |
| 5.20 | Check whether the model simply predicts the unconditional mean or event prevalence. | BLOCKED | Inventory and phase evidence 5. No matched model and benchmark predictions, fit metadata or out-of-sample losses to audit. | Compare against constant predictions on the same dates. |
| 5.21 | Check probability outputs are finite and within [0, 1]. | PARTIALLY VERIFIED | T::test_output_schema_and_example validates wire constraints. No ML fold predictions exist. | Apply range and finiteness checks to actual prediction files. |
| 5.22 | Check regression outputs are finite and physically/semantically valid under the chosen target definition. | PARTIALLY VERIFIED | T::test_output_schema_and_example validates wire constraints. No ML fold predictions exist. | Apply range and finiteness checks to actual prediction files. |
| 5.23 | Run a sensitivity check for reasonable changes in training-window length and hyperparameters. | BLOCKED | Inventory and phase evidence 5. No matched model and benchmark predictions, fit metadata or out-of-sample losses to audit. | Repeat prespecified training-window and parameter perturbations. |
| 5.24 | Confirm that model complexity improves a relevant metric, not only an incidental secondary metric. | BLOCKED | Inventory and phase evidence 5. No matched model and benchmark predictions, fit metadata or out-of-sample losses to audit. | Compare complexity with the predeclared primary metric. |

### Phase 6 — Integrate financial news and measure its incremental value

**Entity mapping and news preparation**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 6.01 | Define how articles are associated with tickers (provider mapping, curated mapping, or entity recognition). | PARTIALLY VERIFIED | Guide §5.2, S 80–86 and 127–141 describe source identifiers, unknown coverage and the new-story counting interval. No adopted mapping or complete registered news-feature specification exists. | Register the relevant policy and verify it on a dated sample. |
| 6.02 | Validate ticker/company mapping for ambiguous names and ticker changes. | NOT COMPLETED | Inventory and phase evidence 6. No mapped/versioned article sample, duplicate clusters or aggregated ticker features. | Review ambiguous names and historical aliases with dated links. |
| 6.03 | Apply the forecast cutoff to article publication time, not ingestion time. | PARTIALLY VERIFIED | T::test_calendar_news_and_vintage passed for publication, usability and late corrections. There is no actual news feature join. | Check a versioned article corpus and its as-of forecast joins. |
| 6.04 | Define news aggregation windows relative to each forecast origin. | PARTIALLY VERIFIED | Guide §5.2, S 80–86 and 127–141 describe source identifiers, unknown coverage and the new-story counting interval. No adopted mapping or complete registered news-feature specification exists. | Register the relevant policy and verify it on a dated sample. |
| 6.05 | Deduplicate exact and near-duplicate articles to avoid inflated news volume. | NOT COMPLETED | Inventory and phase evidence 6. No mapped/versioned article sample, duplicate clusters or aggregated ticker features. | Test exact and syndicated duplicates against counts. |
| 6.06 | Add structured features such as article count, unique sources, sentiment aggregates, and changes in news volume. | NOT COMPLETED | Inventory and phase evidence 6. No mapped/versioned article sample, duplicate clusters or aggregated ticker features. | Recompute a ticker-day’s news features by hand. |
| 6.07 | Keep missing-news coverage distinct from a true zero-article day. | PARTIALLY VERIFIED | Guide §5.2, S 80–86 and 127–141 describe source identifiers, unknown coverage and the new-story counting interval. No adopted mapping or complete registered news-feature specification exists. | Register the relevant policy and verify it on a dated sample. |
| 6.08 | Add a source-quality or confidence field only if it has a documented definition. | NOT COMPLETED | Inventory and phase evidence 6. No mapped/versioned article sample, duplicate clusters or aggregated ticker features. | Document provenance before using a source-quality field. |

**Text/sentiment features**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 6.09 | Begin with a transparent baseline such as lexicon sentiment or a lightweight classifier. | NOT COMPLETED | Inventory and phase evidence 6. No text preprocessing artifact, sentiment outputs or registered text model. | Evaluate a simple text baseline on a permitted sample. |
| 6.10 | Record model/library version and preprocessing rules for text analysis. | NOT COMPLETED | Inventory and phase evidence 6. No text preprocessing artifact, sentiment outputs or registered text model. | Save text preprocessing rules and model version. |
| 6.11 | Preserve neutral/unknown states rather than forcing every text item into positive or negative. | NOT COMPLETED | Inventory and phase evidence 6. No text preprocessing artifact, sentiment outputs or registered text model. | Test neutral, ambiguous and mixed headlines. |
| 6.12 | Aggregate article features in a way that does not give duplicated stories excessive weight. | NOT COMPLETED | Inventory and phase evidence 6. No text preprocessing artifact, sentiment outputs or registered text model. | Audit weights assigned to duplicated stories. |
| 6.13 | Consider event categories (earnings, guidance, litigation, product, M&A, macro) only after a structured news baseline works. | BLOCKED | S 44–51 defers extensions pending baseline validation. No stable baseline exists. | Review the optional extension after its stated prerequisite. |
| 6.14 | Consider TF-IDF or embeddings only as a separately evaluated extension. | NOT COMPLETED | Inventory and phase evidence 6. No text preprocessing artifact, sentiment outputs or registered text model. | Register TF-IDF/embeddings as a separately evaluated experiment if chosen. |
| 6.15 | Ensure any pretrained model's use and license are compatible with the project. | NOT APPLICABLE | No pretrained news model, conformal method, interval product, risk category or scheduled service, as applicable to this row, is used in the proposed manual pilot (S 31–51, 386). | Reopen if the applicable optional capability is adopted. |

**Incremental-value experiments**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 6.16 | Train/evaluate a market-only model with the same time folds. | NOT COMPLETED | Inventory and phase evidence 6. No matched market-only/news run pair or ablation outputs. | Retain market-only predictions on the agreed folds. |
| 6.17 | Train/evaluate a market-plus-news model using identical target rows and folds. | NOT COMPLETED | Inventory and phase evidence 6. No matched market-only/news run pair or ablation outputs. | Join news-model predictions to the same keys. |
| 6.18 | Optionally evaluate news-only as a diagnostic. | NOT COMPLETED | Inventory and phase evidence 6. No matched market-only/news run pair or ablation outputs. | Record the optional diagnostic decision and result if run. |
| 6.19 | Run ablations: article count only, sentiment only, source diversity, event categories, and text features. | NOT COMPLETED | Inventory and phase evidence 6. No matched market-only/news run pair or ablation outputs. | Save matched news-family ablations. |
| 6.20 | Measure changes in regression losses and classification ranking/probability scores. | NOT COMPLETED | Inventory and phase evidence 6. No matched market-only/news run pair or ablation outputs. | Calculate paired range and probability losses. |
| 6.21 | Evaluate news value around earnings/major events versus ordinary sessions. | NOT COMPLETED | Inventory and phase evidence 6. No matched market-only/news run pair or ablation outputs. | Stratify matched effects by event and ordinary days. |
| 6.22 | Record article coverage and the share of forecast rows with no usable news. | NOT COMPLETED | Inventory and phase evidence 6. No matched market-only/news run pair or ablation outputs. | Report eligible stories and zero/unknown coverage separately. |

**Audit tasks**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 6.23 | Randomly sample articles and manually verify ticker relevance. | BLOCKED | Inventory and phase evidence 6. No article audit sample, human labels, ranked errors or matched predictions. | Review a reproducibly sampled article-to-ticker set. |
| 6.24 | Review sentiment outputs against human-labelled examples, including neutral, mixed, and context-dependent headlines. | BLOCKED | Inventory and phase evidence 6. No article audit sample, human labels, ranked errors or matched predictions. | Compare model output with human annotations and their agreement. |
| 6.25 | Inspect articles near cutoff boundaries, including after-hours and daylight-saving dates. | BLOCKED | Inventory and phase evidence 6. No article audit sample, human labels, ranked errors or matched predictions. | Inspect version receipts on both sides of the cutoff. |
| 6.26 | Verify no article published after cutoff contributes to a feature. | PARTIALLY VERIFIED | T::test_calendar_news_and_vintage passed for publication, usability and late corrections. There is no actual news feature join. | Check a versioned article corpus and its as-of forecast joins. |
| 6.27 | Verify syndicated or near-duplicate stories do not inflate counts. | BLOCKED | Inventory and phase evidence 6. No article audit sample, human labels, ranked errors or matched predictions. | Measure inflation before/after deduplication. |
| 6.28 | Verify no future article body, subsequent correction, or later-added metadata is backfilled into a historical forecast without point-in-time availability. | PARTIALLY VERIFIED | T::test_calendar_news_and_vintage passed for publication, usability and late corrections. There is no actual news feature join. | Check a versioned article corpus and its as-of forecast joins. |
| 6.29 | Check whether coverage differs materially by ticker, sector, or period. | BLOCKED | Inventory and phase evidence 6. No article audit sample, human labels, ranked errors or matched predictions. | Tabulate dated source coverage by sector/issue. |
| 6.30 | Inspect errors in company/entity mapping and quantify mapping coverage. | BLOCKED | Inventory and phase evidence 6. No article audit sample, human labels, ranked errors or matched predictions. | Quantify mapping errors on a labeled review sample. |
| 6.31 | Re-run model comparisons on exactly matched observations; do not compare market-only results on a larger sample with market-plus-news on a smaller one without reporting it. | BLOCKED | Inventory and phase evidence 6. No article audit sample, human labels, ranked errors or matched predictions. | Report unmatched rows and score the paired intersection. |
| 6.32 | Review whether the news model's apparent lift comes from one event, ticker, or period. | BLOCKED | Inventory and phase evidence 6. No article audit sample, human labels, ranked errors or matched predictions. | Decompose lift by event, issue and period. |
| 6.33 | Inspect whether gains remain when duplicate-heavy and low-quality sources are removed. | BLOCKED | Inventory and phase evidence 6. No article audit sample, human labels, ranked errors or matched predictions. | Repeat matched scoring with duplicate-heavy sources removed. |

### Phase 7 — Probability calibration, uncertainty, robustness, and drift

**Probability calibration**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 7.01 | Produce reliability diagrams using out-of-sample predictions. | NOT COMPLETED | Inventory and phase evidence 7. No independently scored probabilities, bins or calibration fits. | Build a reliability plot from untouched predictions with bin counts. |
| 7.02 | Calculate Brier score and log loss. | NOT COMPLETED | Inventory and phase evidence 7. No independently scored probabilities, bins or calibration fits. | Score probabilities and historical event-frequency comparator. |
| 7.03 | Calculate calibration-in-the-large/intercept and calibration slope where sample size supports it. | NOT COMPLETED | Inventory and phase evidence 7. No independently scored probabilities, bins or calibration fits. | Estimate intercept/slope only on supported mixed-class samples. |
| 7.04 | Calculate Expected Calibration Error (ECE) with documented binning and minimum bin counts; do not use ECE alone. | NOT COMPLETED | Inventory and phase evidence 7. No independently scored probabilities, bins or calibration fits. | Recompute ECE from recorded bin boundaries and counts. |
| 7.05 | Compare raw and calibrated probabilities. | NOT COMPLETED | Inventory and phase evidence 7. No independently scored probabilities, bins or calibration fits. | Compare raw and calibrated probabilities on identical rows. |
| 7.06 | Fit Platt scaling or isotonic regression only on an appropriate calibration/validation period, never on final test labels. | NOT COMPLETED | Inventory and phase evidence 7. No independently scored probabilities, bins or calibration fits. | Inspect separate model and calibrator fit cutoffs. |
| 7.07 | Evaluate calibrated probabilities on a later untouched period. | NOT COMPLETED | Inventory and phase evidence 7. No independently scored probabilities, bins or calibration fits. | Score the frozen transform on later untouched dates. |
| 7.08 | Define how the interface will communicate probabilities and sample-size limitations. | VERIFIED | S 31–42, 202–206 and 402–431 require an observable-session legend, event reference, sample size, coverage and sparse-evidence limitations. | None for defining the communication policy. |

**Regression uncertainty**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 7.09 | Inspect residuals by predicted-volatility bucket and regime. | NOT COMPLETED | Inventory and phase evidence 7. No residual panel or validated interval forecasts. | Plot residuals by predicted-range bucket and regime. |
| 7.10 | Consider prediction intervals only after the point forecast is stable. | BLOCKED | S 44–51 defers extensions pending baseline validation. No stable baseline exists. | Review the optional extension after its stated prerequisite. |
| 7.11 | If using conformal methods, select a time-series-aware design and document its assumptions; do not assume ordinary exchangeability holds in financial time series. | NOT APPLICABLE | No pretrained news model, conformal method, interval product, risk category or scheduled service, as applicable to this row, is used in the proposed manual pilot (S 31–51, 386). | Reopen if the applicable optional capability is adopted. |
| 7.12 | Measure empirical interval coverage and average interval width. | NOT APPLICABLE | No pretrained news model, conformal method, interval product, risk category or scheduled service, as applicable to this row, is used in the proposed manual pilot (S 31–51, 386). | Reopen if the applicable optional capability is adopted. |

**Robustness and distribution shift**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 7.13 | Evaluate high-/low-volatility regimes, sectors, ticker groups, and major event periods. | NOT COMPLETED | Inventory and phase evidence 7. No regime score history, drift baseline, monitoring service or rollback record. | Report subgroup counts, coverage and uncertainty alongside losses. |
| 7.14 | Measure performance through time using rolling windows. | NOT COMPLETED | Inventory and phase evidence 7. No regime score history, drift baseline, monitoring service or rollback record. | Publish rolling-window losses against the named baseline. |
| 7.15 | Track input feature distribution changes. | NOT COMPLETED | Inventory and phase evidence 7. No regime score history, drift baseline, monitoring service or rollback record. | Compare features to the fixed reference distribution. |
| 7.16 | Track model residual/loss changes after labels become available. | NOT COMPLETED | Inventory and phase evidence 7. No regime score history, drift baseline, monitoring service or rollback record. | Evaluate rolling residuals after each label matures. |
| 7.17 | Track news-source availability and entity-mapping coverage changes. | NOT COMPLETED | Inventory and phase evidence 7. No regime score history, drift baseline, monitoring service or rollback record. | Count source and mapping failures over time. |
| 7.18 | Define drift alerts as review triggers, not automatic proof that a model is broken. | PARTIALLY VERIFIED | The checklist’s PSI reference and Guide §9 treat deterioration as a reason to investigate. No adopted alert protocol or destinations exist. | Register a specific review trigger, owner and disposition. |
| 7.19 | Define retraining triggers and model rollback rules. | NOT COMPLETED | Inventory and phase evidence 7. No regime score history, drift baseline, monitoring service or rollback record. | Document reviewers, triggers and rollback version selection. |
| 7.20 | Maintain a simple baseline to compare when the ML model degrades. | NOT COMPLETED | Inventory and phase evidence 7. No regime score history, drift baseline, monitoring service or rollback record. | Compare the deployed model and fallback on the same rows. |

**Audit tasks**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 7.21 | Verify calibration is evaluated out of sample and in chronological order. | BLOCKED | Inventory and phase evidence 7. No calibration/drift run records or product-level failure tests. | Audit prediction and calibration fit dates. |
| 7.22 | Verify calibration parameters are not fitted on the final test set. | BLOCKED | Inventory and phase evidence 7. No calibration/drift run records or product-level failure tests. | Reconcile calibration labels to the protected split. |
| 7.23 | Check probability bins have enough observations; merge or suppress sparse bins. | BLOCKED | Inventory and phase evidence 7. No calibration/drift run records or product-level failure tests. | Inspect counts and positive/date support per bin. |
| 7.24 | Compare calibration against the event base rate and an uncalibrated baseline. | BLOCKED | Inventory and phase evidence 7. No calibration/drift run records or product-level failure tests. | Score calibration against both comparator forecasts. |
| 7.25 | Check calibration by time period and major ticker groups where sample size permits. | BLOCKED | Inventory and phase evidence 7. No calibration/drift run records or product-level failure tests. | Report dated subgroup calibration with support counts. |
| 7.26 | Review overconfident false positives and missed high-impact events. | BLOCKED | Inventory and phase evidence 7. No calibration/drift run records or product-level failure tests. | Inspect confident wrong predictions and their outcome vintages. |
| 7.27 | Check prediction intervals for coverage and width; avoid presenting coverage without width. | NOT APPLICABLE | No pretrained news model, conformal method, interval product, risk category or scheduled service, as applicable to this row, is used in the proposed manual pilot (S 31–51, 386). | Reopen if the applicable optional capability is adopted. |
| 7.28 | Check drift calculations use a stable reference period and have minimum sample requirements. | BLOCKED | Inventory and phase evidence 7. No calibration/drift run records or product-level failure tests. | Audit drift-reference selection and minimum counts. |
| 7.29 | Simulate a known data shift or missing-source scenario and verify monitoring detects it. | BLOCKED | Inventory and phase evidence 7. No calibration/drift run records or product-level failure tests. | Inject a known shift and verify the alert log. |
| 7.30 | Review whether the monitoring thresholds are producing too many false alerts or missing meaningful deterioration. | BLOCKED | Inventory and phase evidence 7. No calibration/drift run records or product-level failure tests. | Reconcile alerts and misses to known deterioration episodes. |
| 7.31 | Verify the model falls back or marks a forecast unavailable when required input data is stale or invalid. | PARTIALLY VERIFIED | T::test_market_only_dependencies_and_reason_precedence and schema tests passed for stale inputs and partial abstention. No running product was exercised. | Run the corresponding outage/staleness scenario end to end. |

### Phase 8 — Dashboard, API, and user-facing risk explanation

**Watchlist view**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 8.01 | Display ticker and company name. | NOT COMPLETED | Inventory and phase evidence 8. No implemented watchlist or rendered forecast row. | Inspect a rendered row against the security master. |
| 8.02 | Display target trading session and forecast generation timestamp, including timezone. | NOT COMPLETED | Inventory and phase evidence 8. No implemented watchlist or rendered forecast row. | Compare rendered time and session with the saved forecast. |
| 8.03 | Display predicted next-day volatility with its unit/definition. | NOT COMPLETED | Inventory and phase evidence 8. No implemented watchlist or rendered forecast row. | Compare displayed risk value/unit with the target contract. |
| 8.04 | Display probability of `vol_event_nextday` as a percentage. | NOT COMPLETED | Inventory and phase evidence 8. No implemented watchlist or rendered forecast row. | Check decimal-to-percent rendering on edge values. |
| 8.05 | Display a documented risk category only if category thresholds are justified and versioned. | NOT APPLICABLE | No pretrained news model, conformal method, interval product, risk category or scheduled service, as applicable to this row, is used in the proposed manual pilot (S 31–51, 386). | Reopen if the applicable optional capability is adopted. |
| 8.06 | Display data-quality and freshness status. | NOT COMPLETED | Inventory and phase evidence 8. No implemented watchlist or rendered forecast row. | Compare feed timestamps and flags on a rendered row. |
| 8.07 | Display model and feature version. | NOT COMPLETED | Inventory and phase evidence 8. No implemented watchlist or rendered forecast row. | Resolve displayed version IDs against the predictor/feature registry. |
| 8.08 | Allow sorting by predicted volatility and event probability. | NOT COMPLETED | Inventory and phase evidence 8. No implemented watchlist or rendered forecast row. | Exercise both sort orders and tied estimates. |
| 8.09 | Show unavailable states when data is missing or the model cannot produce a valid estimate. | NOT COMPLETED | Inventory and phase evidence 8. No implemented watchlist or rendered forecast row. | Render available and abstained rows with their reasons. |

**Ticker detail view**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 8.10 | Show recent realised historical volatility/target context. | NOT COMPLETED | Inventory and phase evidence 8. No ticker-detail route, history/context presentation or explanation display. | Verify shown historical ranges against source sessions. |
| 8.11 | Show forecast history against subsequently observed outcomes. | NOT COMPLETED | Inventory and phase evidence 8. No ticker-detail route, history/context presentation or explanation display. | Join each displayed prediction to its own scored vintage. |
| 8.12 | Show recent relevant news with source and published time, where licensing permits. | NOT COMPLETED | Inventory and phase evidence 8. No ticker-detail route, history/context presentation or explanation display. | Check recent articles against source permission and availability. |
| 8.13 | Show the factors most influential to the model only where explanations are technically valid. | NOT COMPLETED | Inventory and phase evidence 8. No ticker-detail route, history/context presentation or explanation display. | Verify every displayed factor has a validated explanation. |
| 8.14 | Label model associations as contributing signals, not causes. | NOT COMPLETED | Inventory and phase evidence 8. No ticker-detail route, history/context presentation or explanation display. | Review wording for unsupported causal claims. |
| 8.15 | Explain what the unusual-event probability means and the reference event definition. | NOT COMPLETED | Inventory and phase evidence 8. No ticker-detail route, history/context presentation or explanation display. | Test whether a reader can identify the event reference. |
| 8.16 | Display model uncertainty and known limitations. | NOT COMPLETED | Inventory and phase evidence 8. No ticker-detail route, history/context presentation or explanation display. | Verify reliability limitations displayed for sparse samples. |

**Model-health view**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 8.17 | Display current data freshness and latest successful pipeline run. | NOT COMPLETED | Inventory and phase evidence 8. No model-health view or saved performance/freshness display. | Compare run-health view to the last successful run log. |
| 8.18 | Display recent sample size and evaluation period for reported metrics. | NOT COMPLETED | Inventory and phase evidence 8. No model-health view or saved performance/freshness display. | Check sample size and period against the evaluation report. |
| 8.19 | Display baseline comparison and calibration status. | NOT COMPLETED | Inventory and phase evidence 8. No model-health view or saved performance/freshness display. | Verify baseline and calibration displays against saved scores. |
| 8.20 | Display missingness, ticker coverage, and drift warnings. | NOT COMPLETED | Inventory and phase evidence 8. No model-health view or saved performance/freshness display. | Inject a known coverage or drift issue and inspect its display. |
| 8.21 | Link to methodology and model limitations. | NOT COMPLETED | Inventory and phase evidence 8. No model-health view or saved performance/freshness display. | Follow the methodology and limitations links from the UI. |

**Engineering**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 8.22 | Keep prediction generation separate from presentation logic. | NOT COMPLETED | Inventory and phase evidence 8. No application serving the batch contract, API or accessible front end. | Trace a served forecast back to a separate inference artifact. |
| 8.23 | Define a stable API or batch-output schema. | PARTIALLY VERIFIED | J 0.1.0 is adopted for the pilot. Stable release compatibility and real registries remain unverified. | Approve the contract and demonstrate real-record compatibility. |
| 8.24 | Validate incoming ticker/date requests. | NOT COMPLETED | Inventory and phase evidence 8. No application serving the batch contract, API or accessible front end. | Exercise malformed ticker/date requests. |
| 8.25 | Add error handling for provider downtime and missing forecasts. | NOT COMPLETED | Inventory and phase evidence 8. No application serving the batch contract, API or accessible front end. | Test downtime, retry and user-visible error states. |
| 8.26 | Add loading, empty, error, stale-data, and degraded-model states. | NOT COMPLETED | Inventory and phase evidence 8. No application serving the batch contract, API or accessible front end. | Exercise loading, empty, stale and degraded views. |
| 8.27 | Add responsive layout and basic keyboard accessibility. | NOT COMPLETED | Inventory and phase evidence 8. No application serving the batch contract, API or accessible front end. | Check keyboard traversal and layout at narrow widths. |
| 8.28 | Add a clear non-advice disclaimer and intended-use statement. | NOT COMPLETED | Inventory and phase evidence 8. No application serving the batch contract, API or accessible front end. | Inspect the actual report's intended-use statement. |
| 8.29 | Add a demo mode with clearly labelled sample data if live data cannot be shared. | NOT COMPLETED | Inventory and phase evidence 8. No application serving the batch contract, API or accessible front end. | Inspect labels and data provenance in demo mode. |

**Audit tasks**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 8.30 | Verify every displayed prediction has a forecast origin and target session. | BLOCKED | Inventory and phase evidence 8. No rendered UI, browser evidence or participant results to inspect. | Compare all displayed origins/targets against saved output. |
| 8.31 | Verify timezone display is unambiguous (prefer ET for market timing and UTC in technical metadata). | BLOCKED | Inventory and phase evidence 8. No rendered UI, browser evidence or participant results to inspect. | Check timezone labels on both sides of DST. |
| 8.32 | Verify percentage/probability formatting is not confused with volatility units. | BLOCKED | Inventory and phase evidence 8. No rendered UI, browser evidence or participant results to inspect. | Compare probability percentages and range units in the UI. |
| 8.33 | Verify dashboard values match the saved inference output exactly. | BLOCKED | Inventory and phase evidence 8. No rendered UI, browser evidence or participant results to inspect. | Reconcile all rendered numeric values with the underlying records. |
| 8.34 | Verify stale or missing data cannot appear as a current valid forecast. | PARTIALLY VERIFIED | T::test_market_only_dependencies_and_reason_precedence and schema tests passed for stale inputs and partial abstention. No running product was exercised. | Run the corresponding outage/staleness scenario end to end. |
| 8.35 | Verify unavailable, low-confidence, and data-degraded states are clear. | BLOCKED | Inventory and phase evidence 8. No rendered UI, browser evidence or participant results to inspect. | Ask reviewers to distinguish unavailable and degraded output. |
| 8.36 | Ask at least 3–5 test users to explain what the forecast and event probability mean; record misunderstandings. | BLOCKED | Inventory and phase evidence 8. No rendered UI, browser evidence or participant results to inspect. | Retain the requested user-study responses and misunderstandings. |
| 8.37 | Check whether the user can identify the date the forecast applies to without assistance. | BLOCKED | Inventory and phase evidence 8. No rendered UI, browser evidence or participant results to inspect. | Record whether participants identify the target session unaided. |
| 8.38 | Check keyboard navigation, visible focus, contrast, and readable text size. | BLOCKED | Inventory and phase evidence 8. No rendered UI, browser evidence or participant results to inspect. | Run focus, keyboard, contrast and responsive-layout tests. |
| 8.39 | Check that no UI copy implies guaranteed outcomes or personalised investment advice. | BLOCKED | Inventory and phase evidence 8. No rendered UI, browser evidence or participant results to inspect. | Audit complete UI copy for direction, guarantees and advice. |
| 8.40 | Check that displayed explanations do not overstate causal interpretation. | BLOCKED | Inventory and phase evidence 8. No rendered UI, browser evidence or participant results to inspect. | Review causal wording in displayed explanations. |
| 8.41 | Confirm licensed article content is not displayed beyond permitted use. | BLOCKED | Inventory and phase evidence 8. No rendered UI, browser evidence or participant results to inspect. | Compare displayed text to permitted license scope. |

### Phase 9 — Release readiness, reproducibility, and ongoing monitoring

**Reproducibility and packaging**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 9.01 | Pin or constrain dependency versions and document the Python/runtime version. | PARTIALLY VERIFIED | Read README, CHANGELOG, S 319–386, prior audit and T. Skill installation, fixture tests, wire metadata and failure rules exist. Application packaging, release and end-to-end evidence are absent. | Complete and verify the specific product-level deliverable in the checklist row. |
| 9.02 | Add setup instructions and environment-variable examples without real secrets. | PARTIALLY VERIFIED | Read README, CHANGELOG, S 319–386, prior audit and T. Skill installation, fixture tests, wire metadata and failure rules exist. Application packaging, release and end-to-end evidence are absent. | Complete and verify the specific product-level deliverable in the checklist row. |
| 9.03 | Add a one-command or clearly documented workflow to rebuild a sample dataset, features, model, and demo forecast where licensing permits. | NOT COMPLETED | Inventory and phase evidence 9. No release runtime, dependency lock, sample rebuild command or tagged artifact set. | Run the documented sample rebuild from an empty output directory. |
| 9.04 | Add automated tests for data validation, timestamp alignment, labels, feature generation, prediction schema, and fallback behaviour. | PARTIALLY VERIFIED | Read README, CHANGELOG, S 319–386, prior audit and T. Skill installation, fixture tests, wire metadata and failure rules exist. Application packaging, release and end-to-end evidence are absent. | Complete and verify the specific product-level deliverable in the checklist row. |
| 9.05 | Add continuous integration for formatting, linting, and tests if practical. | NOT COMPLETED | Inventory and phase evidence 9. No release runtime, dependency lock, sample rebuild command or tagged artifact set. | Exercise formatting, lint and tests on a known revision. |
| 9.06 | Record code commit and config/data/model versions for the release. | NOT COMPLETED | Inventory and phase evidence 9. No release runtime, dependency lock, sample rebuild command or tagged artifact set. | Resolve all release versions from a single manifest. |
| 9.07 | Save a small permitted sample dataset or synthetic fixture so the pipeline can be tested without paid credentials. | PARTIALLY VERIFIED | Read README, CHANGELOG, S 319–386, prior audit and T. Skill installation, fixture tests, wire metadata and failure rules exist. Application packaging, release and end-to-end evidence are absent. | Complete and verify the specific product-level deliverable in the checklist row. |
| 9.08 | Document the steps required to use live providers. | NOT COMPLETED | Inventory and phase evidence 9. No release runtime, dependency lock, sample rebuild command or tagged artifact set. | Have another person reproduce the provider setup from instructions. |

**Documentation and risk**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 9.09 | Complete the project README with scope, setup, architecture, outputs, and demo instructions. | PARTIALLY VERIFIED | Read README, CHANGELOG, S 319–386, prior audit and T. Skill installation, fixture tests, wire metadata and failure rules exist. Application packaging, release and end-to-end evidence are absent. | Complete and verify the specific product-level deliverable in the checklist row. |
| 9.10 | Complete the data card with sources, time coverage, gaps, licenses/terms, processing, and known biases. | NOT COMPLETED | Inventory and phase evidence 9. No complete product release dossier or model/data card. | Trace every data-card claim to a permitted versioned dataset. |
| 9.11 | Complete the model card with target definitions, features, evaluation design, results, limitations, and intended use. | NOT COMPLETED | Inventory and phase evidence 9. No complete product release dossier or model/data card. | Trace model-card claims to saved target, split and evaluation artifacts. |
| 9.12 | Document known failure modes and fallback behaviour. | PARTIALLY VERIFIED | Read README, CHANGELOG, S 319–386, prior audit and T. Skill installation, fixture tests, wire metadata and failure rules exist. Application packaging, release and end-to-end evidence are absent. | Complete and verify the specific product-level deliverable in the checklist row. |
| 9.13 | Run a secret scan and inspect Git history for accidental credentials. | BLOCKED | Current working-copy pattern scan found no matching files. git status and git log failed because .git is unavailable. | Repeat against identified public repository and its complete history. |
| 9.14 | Check repository contents for licensed data or article text that should not be public. | VERIFIED | Inspected the hidden/ignored working-copy inventory, the JSON fixture and graph cache, and read the repository documents. No provider dataset or copied news corpus was found. Historical publication is assessed separately. | None for this working-copy content review. |
| 9.15 | Verify open-source dependencies and model licenses are compatible with the intended use. | NOT COMPLETED | Inventory and phase evidence 9. No complete product release dossier or model/data card. | Review dependency and model license compatibility against intended use. |
| 9.16 | Create a release note distinguishing implemented, evaluated, and planned features. | PARTIALLY VERIFIED | Read README, CHANGELOG, S 319–386, prior audit and T. Skill installation, fixture tests, wire metadata and failure rules exist. Application packaging, release and end-to-end evidence are absent. | Complete and verify the specific product-level deliverable in the checklist row. |

**Operational monitoring**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 9.17 | Define scheduled ingestion/inference cadence, if operating beyond a local demo. | NOT APPLICABLE | No pretrained news model, conformal method, interval product, risk category or scheduled service, as applicable to this row, is used in the proposed manual pilot (S 31–51, 386). | Reopen if the applicable optional capability is adopted. |
| 9.18 | Track pipeline success/failure and last successful data timestamp. | NOT COMPLETED | Inventory and phase evidence 9. No operating service, operational counters, alerts, rollback artifact or runbook. | Read scheduling status and last-success times from run history. |
| 9.19 | Track missing data and source/API outages. | NOT COMPLETED | Inventory and phase evidence 9. No operating service, operational counters, alerts, rollback artifact or runbook. | Reconcile outage/missingness counters with source incidents. |
| 9.20 | Track forecast volume, invalid-output rate, and unavailable forecasts. | NOT COMPLETED | Inventory and phase evidence 9. No operating service, operational counters, alerts, rollback artifact or runbook. | Count valid and abstained forecasts against eligible origins. |
| 9.21 | Once outcomes mature, calculate rolling forecast performance and calibration. | NOT COMPLETED | Inventory and phase evidence 9. No operating service, operational counters, alerts, rollback artifact or runbook. | Score delayed outcomes relative to the frozen forecast. |
| 9.22 | Define alert thresholds and who reviews each alert. | NOT COMPLETED | Inventory and phase evidence 9. No operating service, operational counters, alerts, rollback artifact or runbook. | Trigger alerts and verify named reviewers receive them. |
| 9.23 | Define retraining review criteria; do not auto-retrain on every drift signal. | NOT COMPLETED | Inventory and phase evidence 9. No operating service, operational counters, alerts, rollback artifact or runbook. | Verify drift prompts review under documented retraining rules. |
| 9.24 | Version new data, features, labels, and models. | NOT COMPLETED | Inventory and phase evidence 9. No operating service, operational counters, alerts, rollback artifact or runbook. | Reproduce versions after a controlled sample update. |
| 9.25 | Maintain a rollback path to a previous model or a baseline. | NOT COMPLETED | Inventory and phase evidence 9. No operating service, operational counters, alerts, rollback artifact or runbook. | Restore the reference model and confirm recorded predictions. |
| 9.26 | Define a cadence for reviewing source terms, costs, and access limits. | NOT COMPLETED | Inventory and phase evidence 9. No operating service, operational counters, alerts, rollback artifact or runbook. | Show a dated review or schedule for terms and cost changes. |

**Audit tasks**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| 9.27 | Perform a clean-environment setup test using only the README. | BLOCKED | Inventory and phase evidence 9. No release commit, clean-environment run, monitoring service or end-to-end predictions. | Follow the README in a new environment and record the run. |
| 9.28 | Re-run the example end to end from a clean checkout or new virtual environment. | BLOCKED | Inventory and phase evidence 9. No release commit, clean-environment run, monitoring service or end-to-end predictions. | Rebuild the sample end to end from a clean checkout. |
| 9.29 | Verify all tests pass in the release commit. | BLOCKED | Inventory and phase evidence 9. No release commit, clean-environment run, monitoring service or end-to-end predictions. | Run required suites on the identified release commit. |
| 9.30 | Run dependency/security checks available in the workflow. | BLOCKED | Inventory and phase evidence 9. No release commit, clean-environment run, monitoring service or end-to-end predictions. | Run the registered security/dependency tooling on the release. |
| 9.31 | Inspect public repository contents and Git history for secrets and restricted data. | BLOCKED | Current working-copy pattern scan found no matching files. git status and git log failed because .git is unavailable. | Repeat against identified public repository and its complete history. |
| 9.32 | Confirm model outputs can be traced to source data, feature version, label definition, and model version. | PARTIALLY VERIFIED | Read README, CHANGELOG, S 319–386, prior audit and T. Skill installation, fixture tests, wire metadata and failure rules exist. Application packaging, release and end-to-end evidence are absent. | Complete and verify the specific product-level deliverable in the checklist row. |
| 9.33 | Confirm all charts/tables in the report are generated from saved evaluation outputs, not manually typed values. | BLOCKED | Inventory and phase evidence 9. No release commit, clean-environment run, monitoring service or end-to-end predictions. | Regenerate plots and tables from saved outputs and compare. |
| 9.34 | Check documentation claims against the actual code and run logs. | VERIFIED | Compared README, S, previous audit, actual validator source, current outputs and absence of experiment logs. Candidate status, schema and fixture claims agree with the inspected tree. | Repeat at release if implementation or claims change. |
| 9.35 | Test rollback to the previous stable model or baseline. | BLOCKED | Inventory and phase evidence 9. No release commit, clean-environment run, monitoring service or end-to-end predictions. | Rehearse rollback and confirm serving the prior version. |
| 9.36 | Simulate an API/data-source outage and verify the product does not show falsely current forecasts. | PARTIALLY VERIFIED | T::test_market_only_dependencies_and_reason_precedence and schema tests passed for stale inputs and partial abstention. No running product was exercised. | Run the corresponding outage/staleness scenario end to end. |
| 9.37 | Review monitoring alert thresholds and alert destinations. | BLOCKED | Inventory and phase evidence 9. No release commit, clean-environment run, monitoring service or end-to-end predictions. | Inspect alert criteria and delivery destinations. |
| 9.38 | Complete a final known-limitations review. | BLOCKED | Inventory and phase evidence 9. No release commit, clean-environment run, monitoring service or end-to-end predictions. | Archive a release-specific limitations review and evidence. |

### Recommended immediate execution order

**Recommended immediate execution order**

| ID | Original task | Status | Evidence inspected and finding | Remaining work |
|---|---|---|---|---|
| R.01 | Complete Phase 0: freeze the volatility target, unusual-event label, forecast cutoff, pilot universe, and evaluation protocol. | FAILED | Phase 0 completion audit and current hard-gate review. | Satisfy the Phase 0 exit requirement in §H. |
| R.02 | Complete Phase 1: verify at least one usable market-data source and one usable news source/dataset, including access from Indonesia and terms of use. | BLOCKED | Phase 1 exit evidence absent, and Phase 0 remains closed to progression. | Satisfy the Phase 1 exit requirement in §H. |
| R.03 | Complete Phase 2 for a small pilot sample: ingest, validate, store, and reproduce the same data. | BLOCKED | Phase 2 exit evidence absent, and Phase 0 remains closed to progression. | Satisfy the Phase 2 exit requirement in §H. |
| R.04 | Complete Phase 3 for market data only: create labels/features and prove zero timestamp leakage. | BLOCKED | Phase 3 exit evidence absent, and Phase 0 remains closed to progression. | Satisfy the Phase 3 exit requirement in §H. |
| R.05 | Complete Phase 4: create chronological splits and benchmark results. | BLOCKED | Phase 4 exit evidence absent, and Phase 0 remains closed to progression. | Satisfy the Phase 4 exit requirement in §H. |
| R.06 | Complete Phase 5: test market-only ML against the benchmarks. | BLOCKED | Phase 5 exit evidence absent, and Phase 0 remains closed to progression. | Satisfy the Phase 5 exit requirement in §H. |
| R.07 | Only then continue to Phase 6 and test whether news adds value. | BLOCKED | Phase 6 exit evidence absent, and Phase 0 remains closed to progression. | Satisfy the Phase 6 exit requirement in §H. |

## D. Assurance metrics scorecard

Measurement date for every row: **20 November 2026**. Phase 0 design measurements use S, D, J 0.1.0, T and A. The pilot has a prospective evaluation period. No phase has a registered market-data or fitted model version. Fixture vintages and hypothetical future session dates identify test cases only. For unmeasured rows the calculation column gives the missing test, not an executed calculation. Reported zeros for counts of selected policies or registered artifacts come from the file inventory and decision records. Empty empirical populations never count as 0% violations or 100% coverage.

### Phase 0 — Freeze the problem specification

| ID and metric | Type | Original gate / interpretation | Actual result and supporting evidence | Calculation or required measurement | Verdict |
|---|---|---|---|---|---|
| M0.1 Target definitions | Hard gate | 100% of targets have a formula, unit, target window, and threshold rule | 2/2 proposed targets have formula, units, window and applicable threshold rule (S 202–267). | Inspect definitions, decisions and artifacts; compare to A §C and current T results. | PASS |
| M0.2 Forecast cutoff | Hard gate | One explicit cutoff with timezone and after-hours rule | One explicit origin, 18:00 America/New_York, with inclusive usability and a before-open delivery deadline. Tested clock boundaries, DST and early closes. | Read the bound policy, roster and date manifest. | PASS |
| M0.3 Target reproducibility | Hard gate | Same input snapshot and config produce identical labels | Two normalized fixture vintages agree in prior independent SQL/Python review, reproduced by T on the Python path. No permitted raw snapshot/config pair. | Inspect definitions, decisions and artifacts; compare to A §C and current T results. | BLOCKED |
| M0.4 Universe definition | Hard gate | 100% of initial tickers have a documented inclusion rule | 2/2 initial tickers (100%) have selection reasons, dated SEC issue identity, a common eligibility policy and a prospective effective interval. | Read the bound policy, roster and date manifest. | PASS |
| M0.5 Evaluation plan | Hard gate | Chronological split and metrics documented before model selection | One prospective schedule bound by hash for both issues. The validator recomputed 60 warm-up sessions and five 40-date blocks with prespecified fit instants and a fixed terminal test. | Read the bound policy, roster and date manifest. | PASS |
| M0.6 Open decisions | Quality target | Every unresolved decision has an owner, next action, and due milestone | 7/7 explicitly unresolved original decision IDs have accountable roles, actions and milestones in D and its dated crosswalk (A §C). | Inspect definitions, decisions and artifacts; compare to A §C and current T results. | PASS |

### Phase 1 — Data-provider and source feasibility audit

| ID and metric | Type | Original gate / interpretation | Actual result and supporting evidence | Calculation or required measurement | Verdict |
|---|---|---|---|---|---|
| M1.1 Access test | Hard gate | Successful authenticated or permitted sample retrieval from the intended environment | Unmeasured. Missing provider feasibility sample, dated permissions and approved scope. | Inspect a permitted retrieval receipt from the intended environment. | BLOCKED |
| M1.2 Market history coverage | Quality target | Aim for at least 99% of expected sessions for the selected pilot tickers and period; every gap must be explained | Unmeasured. Missing provider feasibility sample, dated permissions and approved scope. | Compare accepted issue-sessions with the exchange roster/calendar denominator and classify gaps. | BLOCKED |
| M1.3 News timestamp usability | Hard gate | Every article used by the model has a parseable publication timestamp or is excluded | Unmeasured. Missing provider feasibility sample, dated permissions and approved scope. | Parse eligible article timestamps and count exclusions. | BLOCKED |
| M1.4 Licensing status | Hard gate | No unresolved prohibition on the intended storage, transformation, training, or demo use | Unmeasured. Missing provider feasibility sample, dated permissions and approved scope. | Review dated terms for each intended use. | NOT VERIFIED |
| M1.5 Cost feasibility | Quality target | Expected usage is within an explicitly stated project budget or a documented free-tier limit | Unmeasured. Missing provider feasibility sample, dated permissions and approved scope. | Cost the expected request, record and storage volumes against the stated budget. | NOT VERIFIED |
| M1.6 Fallback plan | Quality target | A fallback or a documented single-provider risk exists for each critical data family | Unmeasured. Missing provider feasibility sample, dated permissions and approved scope. | Inspect the fallback or explicit single-source risk per family. | NOT VERIFIED |
| M1.7 Source reproducibility | Quality target | A sample request can be repeated and its retrieval parameters/schema are recorded | Unmeasured. Missing provider feasibility sample, dated permissions and approved scope. | Repeat the recorded sample request and compare schema and parameters. | BLOCKED |

### Phase 2 — Data ingestion, storage, and quality controls

| ID and metric | Type | Original gate / interpretation | Actual result and supporting evidence | Calculation or required measurement | Verdict |
|---|---|---|---|---|---|
| M2.1 Schema validity | Hard gate | 100% of accepted rows conform to the declared schema | Unmeasured. Missing canonical ingestion tables and run manifests. | Validate all accepted records against canonical ingestion schemas. | BLOCKED |
| M2.2 Duplicate canonical market keys | Hard gate | 0 unresolved duplicates after canonical deduplication | Unmeasured. Missing canonical ingestion tables and run manifests. | Group market rows by canonical issue/session key and count unresolved duplicates. | BLOCKED |
| M2.3 Duplicate news IDs | Hard gate | 0 unresolved exact duplicates in the model input table | Unmeasured. Missing canonical ingestion tables and run manifests. | Count unresolved duplicate article keys. | BLOCKED |
| M2.4 Missing market sessions | Quality target | Aim for >=99% coverage in the pilot universe; every missing session is classified as holiday, halt, provider gap, or known issue | Unmeasured. Missing canonical ingestion tables and run manifests. | Reconcile observed versus expected sessions, classifying gaps. | BLOCKED |
| M2.5 Invalid OHLC rows | Hard gate | 0 invalid rows in the modelling dataset; rejected rows retained in an audit log | Unmeasured. Missing canonical ingestion tables and run manifests. | Count modelling rows violating OHLC invariants and reconcile rejection logs. | BLOCKED |
| M2.6 Timestamp parse success | Hard gate | 100% for records eligible for model use; unusable records excluded and counted | Unmeasured. Missing canonical ingestion tables and run manifests. | Count parseable eligible versions and excluded records. | BLOCKED |
| M2.7 Idempotency | Hard gate | Re-running the same ingestion does not change canonical row counts or values, except explicitly documented source revisions | Unmeasured. Missing canonical ingestion tables and run manifests. | Diff canonical values and counts on two identical retrievals. | BLOCKED |
| M2.8 Lineage completeness | Quality target | 100% of partitions have source and retrieval metadata | Unmeasured. Missing canonical ingestion tables and run manifests. | Resolve each partition to source and retrieval metadata. | BLOCKED |
| M2.9 Recovery | Quality target | Simulated transient failure can resume without duplication or data loss | Unmeasured. Missing canonical ingestion tables and run manifests. | Replay an interrupted run and reconcile every partition. | BLOCKED |

### Phase 3 — Define labels, build features, and prove leakage safety

| ID and metric | Type | Original gate / interpretation | Actual result and supporting evidence | Calculation or required measurement | Verdict |
|---|---|---|---|---|---|
| M3.1 Feature timestamp violations | Hard gate | **0** features use data published/available after forecast origin | Unmeasured. Missing versioned label/feature panel and processing records. | Compare each feature dependency’s usable time to its cutoff. | BLOCKED |
| M3.2 Target-session leakage | Hard gate | **0** target-session outcome fields appear in features | Unmeasured. Missing versioned label/feature panel and processing records. | Inspect all feature columns and joins for forward outcome fields. | BLOCKED |
| M3.3 Label alignment tests | Hard gate | 100% of known test fixtures map to the expected target session and value | Unmeasured. Missing versioned label/feature panel and processing records. | Run the phase label adapter over all known fixtures and compare dates and labels. | BLOCKED |
| M3.4 Threshold provenance | Hard gate | 100% of event labels store the historical threshold/window used | Unmeasured. Missing versioned label/feature panel and processing records. | Resolve each event label to its frozen threshold and input manifest. | BLOCKED |
| M3.5 Preprocessing leakage | Hard gate | All fitted transforms are trained only on the relevant training fold | Unmeasured. Missing versioned label/feature panel and processing records. | Compare each transform fit record to its allowed training keys. | BLOCKED |
| M3.6 Invalid target rows | Hard gate | 0 invalid labels retained; all exclusions are counted with reason codes | Unmeasured. Missing versioned label/feature panel and processing records. | Audit accepted/rejected target records and exclusion reasons. | BLOCKED |
| M3.7 Feature null rate | Diagnostic | Report per feature and ticker; remove or justify high-null features. No universal threshold without data context | Unmeasured. Missing versioned label/feature panel and processing records. | Compute null fractions by issue and feature. | BLOCKED |
| M3.8 Label event rate | Diagnostic | Report overall, per ticker, and per period; investigate extreme imbalance and abrupt changes | Unmeasured. Missing versioned label/feature panel and processing records. | Compute event prevalence by issue and period. | BLOCKED |
| M3.9 Rebuild consistency | Quality target | Same data/config/code version reproduces labels and features exactly or within documented numeric tolerance | Unmeasured. Missing versioned label/feature panel and processing records. | Rebuild identical inputs and compare versioned outputs. | BLOCKED |

### Phase 4 — Establish the benchmark and evaluation harness

| ID and metric | Type | Original gate / interpretation | Actual result and supporting evidence | Calculation or required measurement | Verdict |
|---|---|---|---|---|---|
| M4.1 Chronological order | Hard gate | Every training period precedes its validation/test period | Unmeasured. Missing activated trial data and saved baseline evaluations. | Check every training/evaluation boundary and label maturity. | BLOCKED |
| M4.2 Split contamination | Hard gate | 0 duplicated ticker-date observations across incompatible splits | Unmeasured. Missing activated trial data and saved baseline evaluations. | Intersect incompatible sets of issue/date keys. | BLOCKED |
| M4.3 Final test isolation | Hard gate | No model/feature/threshold tuning based on final test scores | Unmeasured. Missing activated trial data and saved baseline evaluations. | Inspect first lock and subsequent test access/use. | BLOCKED |
| M4.4 Baseline availability | Hard gate | At least one regression baseline and one classification baseline are evaluated | 0 evaluated regression and 0 evaluated probability baselines in the inventory. | Count evaluated regression and probability baselines. | FAIL |
| M4.5 Metric reproducibility | Hard gate | Repeated evaluation with same artifacts/config produces same results within numeric tolerance | Unmeasured. Missing activated trial data and saved baseline evaluations. | Repeat scoring on immutable predictions and compare. | BLOCKED |
| M4.6 Baseline event prevalence | Diagnostic | Report prevalence and always-positive/always-negative reference behaviour where relevant | Unmeasured. Missing activated trial data and saved baseline evaluations. | Calculate prevalence and trivial references on scored observations. | BLOCKED |
| M4.7 Fold stability | Diagnostic | Report mean, median, range, and fold-level dispersion; investigate isolated exceptional folds | Unmeasured. Missing activated trial data and saved baseline evaluations. | Aggregate per-fold results and inspect dispersion. | BLOCKED |
| M4.8 Uncertainty around differences | Quality target | Report confidence intervals for important model-vs-baseline comparisons when sample size permits | Unmeasured. Missing activated trial data and saved baseline evaluations. | Resample paired dates and evaluate uncertainty where support suffices. | BLOCKED |

### Phase 5 — Train and evaluate market-only ML models

| ID and metric | Type | Original gate / interpretation | Actual result and supporting evidence | Calculation or required measurement | Verdict |
|---|---|---|---|---|---|
| M5.1 Invalid predictions | Hard gate | 0 NaN/Inf predictions; classification probabilities within [0, 1] | Unmeasured. Missing fitted market models and fold predictions. | Check finite values, nonnegative range and probability bounds. | BLOCKED |
| M5.2 Baseline comparison | Decision metric | Compare on identical observations and folds; report relative and absolute difference | Unmeasured. Missing fitted market models and fold predictions. | Join paired candidate and baseline predictions on identical origins. | BLOCKED |
| M5.3 Regression quality | Decision metric | MAE/RMSE and QLIKE where appropriate; model should improve a preselected primary loss or explain why it does not | Unmeasured. Missing fitted market models and fold predictions. | Calculate registered range loss and compare on matched rows. | BLOCKED |
| M5.4 Classification quality | Decision metric | PR-AUC plus Brier/log loss; compare to event-frequency baseline | Unmeasured. Missing fitted market models and fold predictions. | Compute AP and probability losses with prevalence comparator. | BLOCKED |
| M5.5 Fold consistency | Quality target | Improvement should not be driven by one exceptional fold; inspect signs and magnitudes across folds | Unmeasured. Missing fitted market models and fold predictions. | Compare improvement signs and sizes by fold. | BLOCKED |
| M5.6 Paired uncertainty | Quality target | Prefer confidence interval for per-date loss difference; promotion is stronger when the interval supports improvement | Unmeasured. Missing fitted market models and fold predictions. | Estimate interval for paired date-level differences. | BLOCKED |
| M5.7 Model complexity | Diagnostic | Record feature count, parameters, and tuning budget; favour simpler models when performance is comparable | Unmeasured. Missing fitted market models and fold predictions. | Read feature count, parameters and search budget per trial. | BLOCKED |
| M5.8 Subgroup robustness | Diagnostic | Report per-ticker and per-regime results; investigate systematic failures | Unmeasured. Missing fitted market models and fold predictions. | Compare errors by issue and dated regime. | BLOCKED |

### Phase 6 — Integrate financial news and measure its incremental value

| ID and metric | Type | Original gate / interpretation | Actual result and supporting evidence | Calculation or required measurement | Verdict |
|---|---|---|---|---|---|
| M6.1 News timestamp violations | Hard gate | 0 post-cutoff articles included in any forecast feature | Unmeasured. Missing versioned news corpus and matched news experiments. | Compare article-version availability and publication against origin. | BLOCKED |
| M6.2 Article deduplication | Hard gate | 0 exact duplicate article IDs/URLs in the aggregated input; near-duplicates measured and reviewed | Unmeasured. Missing versioned news corpus and matched news experiments. | Count exact duplicates and review syndicated clusters. | BLOCKED |
| M6.3 Entity mapping quality | Quality target | Manually audit a stratified sample; aim for >=90% correct ticker relevance before relying on mappings at scale | Unmeasured. Missing versioned news corpus and matched news experiments. | Audit a stratified mapping sample and compute relevant fraction. | BLOCKED |
| M6.4 Sentiment quality | Diagnostic / quality target | Evaluate against a human-labelled sample; report class-level precision/recall and annotator agreement; do not claim financial meaning from sentiment alone | Unmeasured. Missing versioned news corpus and matched news experiments. | Compare predictions with annotated articles and measure annotator agreement. | BLOCKED |
| M6.5 News coverage | Diagnostic | Report eligible articles per ticker/day and percentage of rows with no usable news | Unmeasured. Missing versioned news corpus and matched news experiments. | Count eligible articles and distinguish zero from unavailable coverage. | BLOCKED |
| M6.6 Incremental regression value | Decision metric | Compare market+news vs market-only on matched dates using preselected loss (MAE/QLIKE as appropriate) | Unmeasured. Missing versioned news corpus and matched news experiments. | Compare preselected regression loss on matched rows. | BLOCKED |
| M6.7 Incremental probability value | Decision metric | Compare Brier/log loss and PR-AUC on matched dates; calibration must also be checked | Unmeasured. Missing versioned news corpus and matched news experiments. | Score matched probabilities and inspect calibration. | BLOCKED |
| M6.8 Stability of lift | Quality target | Improvement should persist across multiple folds or be explicitly characterised as event-/regime-specific | Unmeasured. Missing versioned news corpus and matched news experiments. | Inspect effects across folds/regimes and concentrated periods. | BLOCKED |
| M6.9 News ablation | Quality target | Report which news components help, do not help, or harm; remove complexity with no demonstrated value | Unmeasured. Missing versioned news corpus and matched news experiments. | Compare registered feature removals on matched predictions. | BLOCKED |

### Phase 7 — Probability calibration, uncertainty, robustness, and drift

| ID and metric | Type | Original gate / interpretation | Actual result and supporting evidence | Calculation or required measurement | Verdict |
|---|---|---|---|---|---|
| M7.1 Brier score / log loss | Decision metric | Must be reported against event-frequency baseline; lower is better | Unmeasured. Missing out-of-sample scores and monitoring records. | Compute paired Brier and log loss on chronological out-of-sample rows. | BLOCKED |
| M7.2 Calibration slope | Diagnostic | Ideal near 1; investigate material over-/under-confidence and include uncertainty intervals | Unmeasured. Missing out-of-sample scores and monitoring records. | Fit calibration slope with support and uncertainty. | BLOCKED |
| M7.3 Calibration intercept | Diagnostic | Ideal near 0 under the chosen convention; investigate systematic probability bias | Unmeasured. Missing out-of-sample scores and monitoring records. | Estimate calibration intercept under documented convention. | BLOCKED |
| M7.4 ECE | Diagnostic | Report with binning scheme and bin counts; an initial target of <=0.05 may be used only when sample sizes support a stable estimate | Unmeasured. Missing out-of-sample scores and monitoring records. | Calculate fixed-bin weighted gaps and report counts. | BLOCKED |
| M7.5 Reliability-bin support | Quality target | Aim for at least 30 observations per displayed bin; otherwise combine bins or show uncertainty | Unmeasured. Missing out-of-sample scores and monitoring records. | Count rows/dates/positives per displayed bin. | BLOCKED |
| M7.6 Prediction interval coverage | Decision metric | For a nominal 90% interval, inspect observed coverage near 90% (for example, an 85–95% review band) together with interval width; this is a heuristic, not a universal guarantee | Unmeasured. Missing out-of-sample scores and monitoring records. | Measure empirical coverage together with interval width. | BLOCKED |
| M7.7 Rolling performance | Diagnostic | Report MAE/QLIKE/Brier or log loss across time windows; define a monitoring baseline | Unmeasured. Missing out-of-sample scores and monitoring records. | Calculate registered losses through time against a reference. | BLOCKED |
| M7.8 Feature drift | Diagnostic | PSI or other drift measures may be used; thresholds such as 0.1/0.2 are heuristics and must be calibrated to this dataset | Unmeasured. Missing out-of-sample scores and monitoring records. | Compare feature distributions against a dated reference. | BLOCKED |
| M7.9 Data-health fallback | Hard gate | Invalid/stale required inputs trigger an explicit unavailable/degraded state, not a fabricated forecast | Unmeasured. Missing out-of-sample scores and monitoring records. | Inject stale input into the actual scoring path and inspect suppression. | BLOCKED |

### Phase 8 — Dashboard, API, and user-facing risk explanation

| ID and metric | Type | Original gate / interpretation | Actual result and supporting evidence | Calculation or required measurement | Verdict |
|---|---|---|---|---|---|
| M8.1 Prediction-to-dashboard consistency | Hard gate | 100% of tested UI values match the underlying prediction record | Unmeasured. Missing running UI and its test records. | Compare rendered values to the saved forecast. | BLOCKED |
| M8.2 Required metadata visibility | Hard gate | 100% of forecast cards show target session, forecast time, model version, and data status | Unmeasured. Missing running UI and its test records. | Inspect required metadata on each displayed card. | BLOCKED |
| M8.3 Stale-data handling | Hard gate | 100% of simulated stale/invalid input cases show a clear degraded or unavailable state | Unmeasured. Missing running UI and its test records. | Simulate stale inputs and verify visible status. | BLOCKED |
| M8.4 Probability formatting | Hard gate | All probabilities are within [0, 1] internally and correctly displayed as percentages | Unmeasured. Missing running UI and its test records. | Compare wire values with displayed percentages. | BLOCKED |
| M8.5 User comprehension | Quality target | At least 4 of 5 test users can correctly explain forecast horizon and event probability after using the interface; investigate any misunderstanding | Unmeasured. Missing running UI and its test records. | Record the number of users correctly interpreting horizon and probability. | BLOCKED |
| M8.6 Accessibility smoke test | Quality target | Keyboard access, visible focus, readable contrast, and responsive layout checked and documented | Unmeasured. Missing running UI and its test records. | Perform keyboard, focus, contrast and responsive checks. | BLOCKED |
| M8.7 UI reliability | Diagnostic | Track failed requests, render errors, and load time; a local demo target of <2 seconds for common view loads is reasonable but hardware-dependent | Unmeasured. Missing running UI and its test records. | Measure failures, render errors and load times in a stated environment. | BLOCKED |
| M8.8 Intended-use clarity | Hard gate | Risk-information purpose and non-advice boundary visible in the product/docs | Risk-only, non-advice boundary explicit in S 5–9. Product visibility is unverified. | Inspect actual product labels and corresponding intended-use docs. | BLOCKED |

### Phase 9 — Release readiness, reproducibility, and ongoing monitoring

| ID and metric | Type | Original gate / interpretation | Actual result and supporting evidence | Calculation or required measurement | Verdict |
|---|---|---|---|---|---|
| M9.1 Automated tests | Hard gate | All required tests pass on the release commit | Unmeasured. Missing identified release and release smoke-test evidence. | Run all required suites on an identified release commit. | BLOCKED |
| M9.2 Clean setup | Hard gate | A clean-environment run succeeds using documented instructions | Unmeasured. Missing identified release and release smoke-test evidence. | Rebuild from release instructions in a clean environment. | BLOCKED |
| M9.3 Reproducibility | Hard gate | A documented run reproduces the same dataset/feature/model outputs within stated tolerances | Unmeasured. Missing identified release and release smoke-test evidence. | Repeat a release run and compare data/features/predictions. | BLOCKED |
| M9.4 Secret exposure | Hard gate | 0 known secrets or restricted raw data in the public repository/history | No matching files in bounded local pattern scan. Public history and repository identity unavailable. | Review the public tree and history for secrets and restricted payloads. | BLOCKED |
| M9.5 Traceability | Hard gate | 100% of released forecasts carry model, feature, data, forecast-time, and target-session identifiers | Unmeasured. Missing identified release and release smoke-test evidence. | Resolve every released forecast to all required versions. | BLOCKED |
| M9.6 Output validity | Hard gate | 0 invalid/non-finite outputs in release smoke tests; safe fallback tested | Unmeasured. Missing identified release and release smoke-test evidence. | Exercise release output validity and failure behaviour. | BLOCKED |
| M9.7 Monitoring coverage | Quality target | Ingestion health, freshness, missingness, prediction validity, and delayed model performance have defined checks | Unmeasured. Missing identified release and release smoke-test evidence. | Inspect registered checks and their corresponding monitoring records. | BLOCKED |
| M9.8 Rollback | Hard gate | Previous stable model/baseline can be restored and verified | Unmeasured. Missing identified release and release smoke-test evidence. | Restore a known baseline/version and validate predictions. | BLOCKED |
| M9.9 Documentation accuracy | Hard gate | 100% of public claims checked against implemented/evaluated state | Current working-copy claims reviewed. No versioned public release or complete public claim inventory. | Reconcile release-facing claims to evaluated artifacts. | NOT VERIFIED |

### Cross-phase review and metric definitions

The twelve cross-phase prompts are an additional review view, not extra hard gates. Their original evidence expectations and observed state follow.

| Area | Question | Expected evidence | Current result |
|---|---|---|---|
| Problem definition | Is the forecast target and timing precise? | Target formulas, forecast cutoff, universe definition | Verified for the design. Formulas, clock and roster are selected. |
| Data access and rights | Can the data be accessed and used as intended? | Source audit, provider terms, access test | Blocked. No entitlement or sample retrieval. |
| Data quality | Are records complete, valid, and traceable? | Data-quality report, manifests, lineage | Blocked. No raw/canonical comparison or manifests. |
| Leakage safety | Could any input contain future information? | Timestamp tests, leakage audit, split manifest | Partial. Timing fixtures pass, no real as-of panel. |
| Evaluation integrity | Does the evaluation simulate future prediction? | Chronological splits, walk-forward results, untouched test policy | Partial. Walk-forward dates and cohorts are locked. Actual run isolation remains unverified. |
| Baseline value | Is the model compared to something meaningful? | Baseline metrics on identical observations | Unmeasured. No baseline predictions. |
| Incremental news value | Does news improve risk estimates beyond market data? | Matched market-only vs market-plus-news experiment | Unmeasured. No matched news run. |
| Probability reliability | Do probabilities correspond to observed frequencies? | Brier/log loss, reliability diagram, calibration report | Unmeasured. No held-out probabilities. |
| Robustness | Where does the system fail or degrade? | Per-period/regime analysis, drift and missingness reports | Unmeasured. No fold/regime outputs. |
| Product clarity | Can users understand the forecast and limitations? | UI QA, user-comprehension notes, intended-use language | Partial. Intended use is explicit, no comprehension test. |
| Reproducibility | Can the project be rerun and audited? | Versioned config, manifests, tests, clean setup | Partial. Local fixture runs pass, release rebuild unavailable. |
| Security and licensing | Are secrets and restricted content protected? | Secret scan, license notes, repository audit | Partial. Working-copy review only, terms and public history unavailable. |

The checklist's metrics reference also defines MAE, RMSE, QLIKE, Spearman rank correlation, PR-AUC, ROC-AUC, Brier, log loss, precision, recall, calibration slope/intercept, ECE, coverage, duplicate rate, missingness, timestamp violations, idempotency difference, freshness lag, fold dispersion, subgroup performance, PSI and interval coverage/width. None has a measured project-panel value or an eligible evaluation period. QLIKE lacks a compatible variance target in the proposed pilot. The phase tables retain the original thresholds and diagnostic classifications.

## E. Technical and scientific findings

- The two adopted pilot outputs answer a next-regular-session risk question. The continuous quantity is relative session range, (H−L)/L. The binary outcome compares it strictly to the issue’s 54th sorted range over the 60 consecutive completed sessions visible at origin. Exact ties are non-events. A missing slot invalidates the threshold. Under T’s correction fixture a range of 0.05 crosses a threshold of 0.04, but does not cross the revised 0.06 threshold at a later origin. There is no independently verified project feed to reproduce eligible session extrema.
- Clock A (official close plus 15 minutes) and clock B (18:00 New York) disagree about a 17:30 after-hours arrival on an ordinary session. Publication, receipt, release and usability all matter. Later corrections must not rewrite an earlier story version. DST, early close, holiday and reinstatement examples pass T. No provider/calendar adapter has been validated over a chosen historical span.
- The membership policy separates effective and knowledge dates, retains exits and follows permanent issue IDs. It rejects projecting current constituents backward. Selection bias and warm-up loss in an actual cohort remain unmeasured.
- Forecasts and outcomes have separate representations. The full origin, series, label version and vintage distinguish otherwise conflicting outcomes. T verifies schema rejection and full-key matching, including null/missing and duplicate cases. A real data/feature/label/model chain and operational failure recovery still need demonstration.
- The evaluation design separates magnitude error, ranking, probability loss and calibration. Single-class discrimination is unavailable, and missing selections retain their places. Its chronological split, fit-time maturity and matched news comparison rules are written. There is no observed Brier, AP, RMSE, calibrated probability, empirical news lift or test-set result. A forecast whose model ID begins “example” is illustrative.
- Working-copy ignore rules and a limited clean signature scan provide evidence about local handling. They do not certify historical public exposure, source terms, geographic access or publication rights.

## F. Missing evidence

Every unchecked row in §C identifies its precise requirement, the inspected evidence, the missing observation or artifact, and the remaining verification. Every unmeasured row in §D specifies its measurement. The absent evidence falls into the following acquisition sequence: permitted provider responses with terms/receipt times; reproducible ingestion and data-quality records; versioned labels and point-in-time features; protected splits and baseline predictions; matched model and news experiments; calibration/monitoring evidence; product and user tests; release provenance, security and rollback evidence. A later artifact cannot establish that an earlier input was available at the historical cutoff.

## G. Corrective action list

| Priority | Affected items | Reason and concrete next action |
|---|---|---|
| Critical | R.01, M0.3 | Replay permitted CAT or KO source observations at the frozen 18:00 origin. Verify both labels, observable-session rules and full/partial output evidence before sign-off. |
| High | 0.08, 0.16–18, M0.3 | The owner approved the workflow, target and roster. Obtain a permitted bounded sample of 60 prior sessions and a target. Independently replay labels and full/partial forecasts against the same manifests. Repeat the Phase 0 gate before authorizing Phase 1. |
| High | Unchecked 1.* and 2.* | Once authorized, verify access/rights and timestamps, select sources, then demonstrate schema, lineage, idempotency, and recovery on a small permitted pilot. |
| High | Unchecked 3.* and 4.* | Produce versioned label/feature rows, audit their time joins, register splits, then reproduce paired baseline results on identical origins. |
| High | Unchecked 5.*–7.* | After baselines, save fold predictions and compare market-only and news models with the same keys. Report calibration, uncertainty and adverse or inconclusive results. |
| High | Unchecked 8.* and 9.* | Test the actual report/dashboard against saved forecasts, perform comprehension/accessibility checks, then demonstrate clean setup, release traceability, fallback and rollback. |
| Medium | W.06, 2.24, 9.13, 9.31 | Identify the authoritative Git repository and audit the complete public history. Keep credential values and licensed raw content out of evidence reports. |
| Low | Release documentation portions of 9.02, 9.09, 9.16 | At release, reconcile product setup instructions and release notes with a clean reproduction. The existing README covers the skill pack. |

Rows marked NOT APPLICABLE need scope review only if their trigger changes. The remaining-work cell of each other incomplete row is its specific follow-up within these priorities. These are future tasks, not phase authorizations.

## H. Phase-by-phase status

### Phase 0 — Freeze the problem specification

**FAIL.** 18 of 22 tasks verified. Four remain partial. Four of seven audit tasks are verified. Assurance results are five PASS including decision tracking, and one BLOCKED for real label reproducibility.

**Exit decision:** Proceed only when the prediction target, forecast timing, initial universe, and evaluation protocol are unambiguous. If a definition changes later, increment its version and rerun affected experiments.

**Required evidence.** Formulas and draft schema exist. The roster, clock and prospective dates are recorded. Raw-to-label and output replay evidence remain due.

### Phase 1 — Data-provider and source feasibility audit

**FAIL.** 3 of 26 tasks verified, 23 remain. Audit tasks verified 1/9. Assurance results: 0 PASS, 0 FAIL, 3 NOT VERIFIED, 4 BLOCKED. Provider audit. S 229–238 and Guide §5 were inspected for the source shortlist and limitations. Inventory contains no source-access audit, dated terms dossier, sample-response bundle, usage budget or source configuration.

**Exit decision:** Do not build the pipeline around a provider until access, timestamp quality, and permitted use have been checked. A dataset may still be used for offline experiments if its limits are clearly documented.

**Required outputs:** `docs/DATA_SOURCE_AUDIT.md`, provider comparison table, API-access proof, license/terms notes, sample schemas, cost estimate, source configuration.

### Phase 2 — Data ingestion, storage, and quality controls

**FAIL.** 0 of 37 tasks verified, 37 remain. Audit tasks verified 0/13. Assurance results: 0 PASS, 0 FAIL, 0 NOT VERIFIED, 9 BLOCKED. Inspected inventory and S 80–108, 127–200, 208–238. No market/news client, ingestion run, partition, raw response, canonical bar table or ingestion-quality report exists.

**Exit decision:** Ingestion is accepted when it is repeatable, idempotent, timestamp-aware, traceable, and produces a documented quality report. Do not treat an API success response as proof of valid data.

**Required outputs:** ingestion modules, data manifests, `docs/DATA_DICTIONARY.md`, ingestion tests, `reports/audits/data_quality_<date>.md`.

### Phase 3 — Define labels, build features, and prove leakage safety

**FAIL.** 0 of 34 tasks verified, 34 remain. Audit tasks verified 0/13. Assurance results: 0 PASS, 0 FAIL, 0 NOT VERIFIED, 9 BLOCKED. Inspected T target, calendar and threshold tests against S 202–317 and inventory. No src/marketpulse/labels or features module, registered panel, feature dictionary or production leakage audit is present.

**Exit decision:** This phase cannot pass with even one unexplained look-ahead path. Any change to forecast cutoff, label formula, event threshold, or feature availability rule requires a new version and an end-to-end evaluation rerun.

**Required outputs:** `src/marketpulse/labels/`, `src/marketpulse/features/`, feature/label dictionary, `docs/LEAKAGE_AUDIT.md`, timestamp tests, label/feature version identifiers.

### Phase 4 — Establish the benchmark and evaluation harness

**FAIL.** 1 of 25 tasks verified, 24 remain. Audit tasks verified 0/10. Assurance results: 0 PASS, 1 FAIL, 0 NOT VERIFIED, 7 BLOCKED. Compared S 388–471 with T evaluation fixtures and inventory. The dated schedule exists. Execution, predictions and fold results are outstanding.

**Exit decision:** The evaluation harness passes when it can reproduce baseline results under chronological splits and make leakage or split mistakes difficult to introduce. Do not proceed to model promotion without this harness.

**Required outputs:** evaluation scripts, split manifests, baseline model definitions, `reports/metrics/baseline_metrics.csv`, baseline report and plots, final-test access rule.

### Phase 5 — Train and evaluate market-only ML models

**FAIL.** 0 of 24 tasks verified, 24 remain. Audit tasks verified 0/11. Assurance results: 0 PASS, 0 FAIL, 0 NOT VERIFIED, 8 BLOCKED. Inspected Guide §§7–8, S 388–471 and inventory. No trained market-only model, tuning log, fold predictions, artifact registry or comparison report exists.

**Promotion rule:** Do not require an arbitrary universal percentage improvement. Before viewing final test results, define the primary decision metric and what minimum practical improvement would matter. Promote the ML model only when it demonstrates repeatable improvement over the relevant baseline, or when a clearly documented product reason justifies keeping it as an experiment. If it does not improve, keep the baseline and record the negative result.

**Required outputs:** training pipelines, model registry or artifact folder, fold predictions, `reports/metrics/market_only_model_comparison.md`, model card draft.

### Phase 6 — Integrate financial news and measure its incremental value

**FAIL.** 0 of 33 tasks verified, 33 remain. Audit tasks verified 0/11. Assurance results: 0 PASS, 0 FAIL, 0 NOT VERIFIED, 9 BLOCKED. Inspected Guide §§5.2, 7 and S 127–141, 434–446. No article archive, news feature table, mapped/labeled sample, news learner, matched predictions or ablation report exists.

**Promotion rule:** The news component is not considered valuable merely because it changes predictions or improves one backtest slice. Retain it as a core feature only if matched, chronological tests show a repeatable benefit on a preselected metric without creating unacceptable calibration, stability, or coverage problems. If no incremental benefit is found, keep the result and simplify the product.

**Required outputs:** news pipeline, entity-mapping audit, article-quality audit, `reports/metrics/news_incremental_value.md`, matched prediction files, news ablation report.

### Phase 7 — Probability calibration, uncertainty, robustness, and drift

**FAIL.** 1 of 31 tasks verified, 30 remain. Audit tasks verified 0/11. Assurance results: 0 PASS, 0 FAIL, 0 NOT VERIFIED, 9 BLOCKED. Inspected S 402–431, 448–471 and inventory. No out-of-sample probability/residual panel, calibrator, interval report, drift time series or monitoring run exists.

**Exit decision:** A model may pass without advanced uncertainty intervals, but it must report honest calibration results, subgroup/time weaknesses, and data-health behaviour. Any probability shown in the UI must have a documented evaluation record.

**Required outputs:** calibration report, reliability plots, `docs/MODEL_CARD.md`, drift-monitoring definitions, uncertainty-method note (if used), model alert/fallback rules.

### Phase 8 — Dashboard, API, and user-facing risk explanation

**FAIL.** 0 of 41 tasks verified, 41 remain. Audit tasks verified 0/12. Assurance results: 0 PASS, 0 FAIL, 0 NOT VERIFIED, 8 BLOCKED. Inspected J, S 31–51 and S 319–386 against inventory. The JSON example is illustrative. No dashboard, request handler, browser test, accessibility run or user-study record exists.

**Exit decision:** A polished dashboard does not compensate for a weak model. The UI passes when it represents outputs faithfully, clearly communicates timing and limitations, and fails safely when inputs are not trustworthy.

**Required outputs:** dashboard, API/output schema, UI test checklist, user-comprehension test notes, `docs/INTENDED_USE.md` or equivalent.

### Phase 9 — Release readiness, reproducibility, and ongoing monitoring

**FAIL.** 2 of 38 tasks verified, 36 remain. Audit tasks verified 1/12. Assurance results: 0 PASS, 0 FAIL, 1 NOT VERIFIED, 8 BLOCKED. Inspected README, .gitignore, CHANGELOG, T, J and inventory. No application release, tagged commit, product demo rebuild, CI pipeline, operational log, release metrics or rollback run exists.

**Exit decision:** Release only when another person can understand the project, reproduce the demo, trace a forecast, and identify the system's limitations. A research extension is optional and should not delay a credible first release.

**Required outputs:** README, data card, model card, release notes, test report, security/secret-scan report, `docs/MONITORING_PLAN.md`, tagged release or stable commit.

## I. Overall project verdict

**FAIL. Do not progress to Phase 1.** The real as-of market sample and independent replay remain outstanding. See the updated Phase 0 completion audit for sign-off conditions.
