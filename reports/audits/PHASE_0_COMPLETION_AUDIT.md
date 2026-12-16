# MarketPulse Phase 0 completion audit

This report preserves the 20 November 2026 assessment. The subsequent review includes a dated source probe, an executable independent label check and the current Phase 1 handoff. [29 November review](PHASE_0_REVIEW_2026-11-29.md)

## A. Executive summary

**Verdict: FAIL. Phase 1 is not authorized.** After the owner's pilot decisions, the 18:00 New York forecast, CAT/KO prospective roster, both targets, schema and evaluation dates are documented. L-01 is the remaining critical blocker. Actual consolidated extrema, cutoff availability and two independent raw-to-label results are unverified.

| Scope | Results |
|---|---|
| Phase 0 planning and audit checkboxes | **22 total:** 18 VERIFIED, 4 PARTIALLY VERIFIED, 0 NOT VERIFIED, 0 FAILED, 0 NOT APPLICABLE. Counts exclude the separate project-wide and assurance tables below. |
| Five applicable hard gates | **4 PASS, 0 FAIL, 1 NOT MEASURED.** H3 requires a permitted as-of price sample and independent replay. |
| Quality target | **1 PASS** for decision tracking. A recorded owner and milestone do not constitute approval. |
| Validation runs | 11 Phase 0 test groups passed, including the adopted roster and hash-bound schedule. The skill validator passed eight skills and eight routing scenarios. |

The attachment left the phase numbers blank. The checklist and latest decision log identify **Phase 0 — Freeze the problem specification** and **Phase 1 — Data-provider and source feasibility audit**. There is no preceding phase to inherit. The earlier audit counted a different set of fifteen wording and disclosure checks. Its updated fourteen passes and one failure are consistent with this verdict. The checklist here requires actual selections and evidence.

### Scope and evidence locations

Numeric S/D/T line references in the original review refer to its pre-remediation snapshot. The named sections, policy files and named checks in the follow-up identify the current evidence. The SHA-256 identifiers in section D identify this working copy. No Git revision could be established.

| Reference | Source and relevant sections |
|---|---|
| P | [Phase checklist](../../MarketPulse_Phase_Checklist_and_Assurance_Plan.md) lines 15–53, 92–137 and 765–798. Phase requirements, general rules, scorecard and sign-off template. |
| G | [Companion guide](../../MarketPulse_Project_Guide.md) §§3–6, 8, 13 and 16. Section 13 gives five Phase 0 deliverables. |
| S | [Canonical specification](../../docs/phase-0/PHASE_0_SPEC.md). Product, population and timing at lines 5–200, targets at 202–317, output at 319–386 and evaluation at 388–471. |
| D | [Decision log](../../docs/phase-0/DECISION_LOG.md) lines 3–96. Original choices, red-team dispositions and 20 November gate record. |
| A | [Prior Phase 0 audit](../../docs/phase-0/PHASE_0_AUDIT.md) sections “Finding-to-change map”, “Phase 0 exit gate” and “Conditions for starting Phase 1”. |
| T | [Phase 0 checker](../../scripts/check_phase0.py) and [skill validator](../../scripts/validate_skills.py). Both were executed for this audit. |
| J | [Forecast schema 0.1.0](../../docs/forecast-output.schema.json) and [saved illustrative instance](../../docs/forecast-output.example.json). |
| Working-copy evidence | [Shared context](../../CONTEXT.md), [README](../../README.md), [ignore rules](../../.gitignore) and a hidden/ignored-file inventory. The current working copy includes Phase 0 configs and a prospective split. It still lacks market source samples, raw receipts and an empirical replay. |

## B. Requirement-by-requirement checklist

The original wording is preserved. “Define” or “specify” can be verified by inspecting a complete definition and challenging it with a counterexample. “Select”, “decide” and tests of actual data require corresponding decisions or records. Action IDs refer to section F.

### Build and planning requirements

| ID | Original checklist item | Status | Verification and evidence | Finding or limitation | Required action |
|---|---|---|---|---|---|
| B01 | Write the product objective in one paragraph: next-session risk estimation, not direction prediction or automated trading. | VERIFIED | Read the objective and scope side by side with the two schema outputs. S 5–9, 44–51 and J. | A single paragraph states next-session risk and excludes directional calls, trading and advice. | None. |
| B02 | Define the initial user and primary user workflow (for example, reviewing a watchlist before the next US session). | VERIFIED | Owner selected manual pre-open coverage of a fixed research watchlist and adopted the per-stock report. See D, owner decisions. | Applies to the specified pilot. | None for this requirement. |
| B03 | Select an initial ticker universe and record the inclusion rules (liquidity, data coverage, listing status, sector representation, and reason for selection). | VERIFIED | Inspected both SEC filing covers and configs/universe.yaml. CAT and KO have stable issue IDs, portfolio entry, shared eligibility rule and individual research reasons. No liquidity or sector quota. Unknown formal sector classifications are retained. | Applies to the specified pilot. | None for this requirement. |
| B04 | Decide whether the first release is a fixed watchlist or a wider cross-sectional universe. | VERIFIED | Owner delegated a small prospective fixed research watchlist. The registered denominator is two from the 20 November origin. | Applies to the specified pilot. | None for this requirement. |
| B05 | Define the forecast origin: exact time, timezone, and whether the system runs after the regular US session close. | VERIFIED | configs/forecast.yaml selects 18:00:00 America/New_York on all regular origin sessions. The boundary is inclusive and delivery must precede the next open. T exercises equality, a late input, UTC conversion and early closes. | Applies to the specified pilot. | None for this requirement. |
| B06 | Define treatment of after-hours and pre-market news. | VERIFIED | Inspected the timestamp matrix and ran the publication, receipt, durability and release-boundary cases. S 127–141 and T 119. | The written rule covers after-hours, pre-market, embargoed and corrected stories. A live news feed is outside this design check. | None for the rule. Validate a news feed before a news extension. |
| B07 | Define target-session logic using the US trading calendar, including holidays and early closes. | VERIFIED | Traced venue-local binding and ran holiday, DST, early-close, cancellation and reinstatement fixtures. S 143–190 and T 119, 147. Cross-checked the published NYSE holiday schedule. | The target mapping is defined, including exceptional changes. Historical notice completeness and the selected adapter still need evidence under C3. | None for specifying the mapping. |
| B08 | Choose a first volatility target that the available data can genuinely support. | PARTIALLY VERIFIED | Compared range, return magnitude and volatility estimators to DATA-01 and the accession evidence in the inventory. S 202–238 and D 43–48. | Relative range is a defensible candidate. Owner selection, permitted access and feed-equivalent extrema remain unverified. | C1, C4. |
| B09 | Write its formula, units, price fields, and limitations. Do not label absolute close-to-close return as realised volatility. | VERIFIED | Recomputed (105−100)/100 and examined the trade-filter and unit rules. S 208–229 and T 173. | The draft gives high, low, USD price basis, eligible regular-session window, denominator and measurement limitations. It distinguishes return magnitude from realised volatility. | None for the written quantity. |
| B10 | Define `vol_event_nextday` mathematically, including its movement/volatility measure, threshold, and historical reference window. | VERIFIED | Rebuilt rank 54 with a second algorithm and compared strict exceedance and ties. S 240–267 and T 173. | The event is a dimensionless binary label from the own-issue range reference. Insufficient history yields null. | None for the mathematical definition. |
| B11 | Specify how event thresholds are recalculated using past data only. | VERIFIED | Added target/future extremes and applied a historical revision before and at its usability boundary. S 248–254 and T 27, 173. | The threshold freezes at each origin, uses only the 60 prior session keys and cannot gain a replacement observation from outside the window. | None for the recalculation rule. |
| B12 | Decide the initial prediction output schema and required metadata. | VERIFIED | The owner adopted the per-stock report, schema 0.1.0 and calendar exception rule. T meta-validates the schema and exercises both outputs and abstention. C5 concerns real profile resolution. | Applies to the specified pilot. | None for this requirement. |
| B13 | Define the main evaluation metrics before training: regression loss, event-ranking metrics, probability scores, and calibration checks. | VERIFIED | Read the loss formulas against the two forecast quantities and checked rare and single-class rules. S 388–446, 459–471 and T 311. | Loss, ranking and calibration measures and aggregations are specified before training. No model metric is claimed. | None. |
| B14 | Define chronological train/validation/test periods and the walk-forward evaluation design. | VERIFIED | The policy binds the roster and prospective-split-2027-v1.json by digest. T recomputes 60 warm-up dates, five 40-session blocks, frozen fit instants and the terminal 18 October–13 December 2027 test. | Applies to the specified pilot. | None for this requirement. |
| B15 | Create a decision log and record unresolved choices rather than silently making assumptions. | VERIFIED | Enumerated and checked unique decision IDs, their status vocabulary and remediation crosswalk. D 3–96 and T 74. | Thirty original IDs are preserved. Open approvals and evidence owners are visible. See the quality-target review in C. | None. |

### Audit requirements

| ID | Original checklist item | Status | Verification and evidence | Finding or limitation | Required action |
|---|---|---|---|---|---|
| A01 | Review the target definition for ambiguity: can two developers independently calculate the same label? | PARTIALLY VERIFIED | Compared the integer cross-product rank query in D below to the Python exact-fraction fixture. S 256–317 and T 173. | Two computational routes agreed on normalized prices. No permitted raw snapshot, config or independent raw-to-label replay exists. | C4. |
| A02 | Verify that each target uses only the intended target session and not adjacent sessions by accident. | PARTIALLY VERIFIED | Traced the session binding and compared an auction high of 105 with an extended-hours high of 130. S 208–229, 256–317 and T 147, 173. | The proposed labels use only the verified target session for their outcome. The event also deliberately has a historical reference. Field-level session assignment on real prints is untested. | C3, C4. |
| A03 | Check that the forecast cutoff precedes every outcome used as a label. | PARTIALLY VERIFIED | Tested scheduled/actual open ordering, intervening sessions, unknown opening evidence and first-vintage delay. S 143–190, 283–296 and T 119, 147. | The guard rejected an opening at the cutoff and invalidated a displaced horizon. 18:00 New York is selected. No actual outcome archive exists for an all-row timing audit. | C3, C4. |
| A04 | Check that the initial ticker universe does not rely on future survival or present-day index membership without documenting the bias. | VERIFIED | Checked the dated nomination basis, two distinct issues and approval knowledge before the first cutoff. No historical index, future coverage or outcome filter enters the fixed research roster. No pre-inception or representative-market claim. | Applies to the specified pilot. | None for this requirement. |
| A05 | Review whether the selected volatility measure aligns with the product's stated purpose. | VERIFIED | Owner adopted regular-session range conditional on an observable traded range. A same-endpoint round trip produces positive range, while a pure overnight gap contributes nothing. This matches the agreed intraday risk question. | Applies to the specified pilot. | None for this requirement. |
| A06 | Confirm that all headline metrics are suitable for the task; accuracy alone is not accepted for a rare event target. | VERIFIED | Matched expected range to squared loss and binary probability to Brier, then inspected paired ranking and calibration and denominator rules. S 402–446, 459–471. | RMSE is in range units. Log loss, AP/ROC-AUC, reliability and prevalence accompany Brier. Single-class discrimination is unavailable. Accuracy is excluded as sole headline. | None. |
| A07 | Conduct a scope review: defer advanced NLP, deployment infrastructure, and research extensions until a market-only baseline exists. | VERIFIED | Compared the scope exclusions to the full checkout inventory, README and guide roadmap. S 44–61 and G §13. | Advanced NLP, deployment and research extensions are deferred. The available Python scripts are validators and fixture checks. No implementation, training result or deployment was found. | None. |

### Project-wide completion rules

These ten rules are evaluated separately from the 22 phase checkboxes.

| Original rule | Status | Evidence, applicability and follow-up |
|---|---|---|
| Every important decision is recorded in the [Phase 0 decision log](../../docs/phase-0/DECISION_LOG.md) or the experiment log. | VERIFIED | Cross-checked D against S, the earlier red-team map and the original blocker IDs. The absence of a separate experiment log is consistent with the absence of experiments. |
| Every dataset has a source, retrieval date, coverage period, schema, timezone, license/terms note, and version or snapshot identifier. | NOT APPLICABLE | No market or news dataset is present. The JSON instance is explicitly illustrative. Onboarding the first source requires provenance and rights evidence under C4. |
| Every feature has a written definition, input fields, lookback window, availability rule, and missing-value treatment. | NOT APPLICABLE | No implemented feature set or feature release is present. S 127–141 and 368–372 specify proposed news eligibility and required baseline inputs. Feature implementation belongs later. |
| Every label has a mathematical definition, target period, and threshold provenance. | VERIFIED | S 202–267 describes both proposed labels, units, session and historical threshold provenance. Actual vintage replay is covered separately by H3. |
| Every model run records code commit, configuration, data version, feature version, label version, model parameters, random seed where relevant, and evaluation period. | NOT APPLICABLE | No model run exists. No performance or run metadata could be measured. |
| No API keys, access tokens, brokerage credentials, or licensed raw data are committed to public Git history. | NOT VERIFIED | The bounded working-copy scan found no matching high-confidence credential signatures. Git history, including any earlier licensed payloads, was inaccessible. See C7. |
| All results distinguish training, validation, and final test data. | NOT APPLICABLE | No experiment or train/validation/test performance results exist. S 448–457 defines how future results are partitioned. |
| Test-set results are not used to repeatedly select features, thresholds, models, or hyperparameters. | NOT APPLICABLE | There has been no test-period performance assessment to inspect. The written isolation rule exists. The test period is fixed prospectively. |
| Dashboard labels make clear that outputs are risk estimates, not buy/sell recommendations or guaranteed predictions. | NOT APPLICABLE | There is no dashboard. The proposed report language and schema communicate risk and abstention. The first-release workflow excludes trade advice. |
| Planned functionality is never described as implemented functionality. | VERIFIED | Compared README, S, D, prior audit and inventory. The schema and fixture checker exist and the pilot, provider access, calibration evidence and execution remain explicitly provisional. |

### Required outputs and explicit exit decision

| Guide §13 Phase 0 deliverable | Status | Artifact and remaining work |
|---|---|---|
| Written volatility target definition | VERIFIED | S 202–229 gives a correctly named session-range risk proxy, with alternatives and limitations. Owner adoption and provider support are assessed in B08 and H3. |
| Written unusual-event definition | VERIFIED | S 240–267 and the independent rank calculation establish the proposed event definition. |
| Chosen forecast cutoff and target-session convention | VERIFIED | The owner adopted 18:00 New York and the displaced-horizon rule. Calendar and timestamp fixtures pass. Real source availability is assessed in H3. |
| Small initial ticker universe | VERIFIED | configs/universe.yaml records CAT and KO, dates, identities, reasons and scope limits. H4 verified 2/2. |
| Shortlist of data providers and a source-access audit | PARTIALLY VERIFIED | S 229–238 discusses Alpaca and FNSPID with documented limitations. No retained accessible, permitted project sample establishes source feasibility. C4. |

**Exit condition: FAILED.** The pilot population, timing, target and evaluation design are specified. H3 remains unmeasured, so actual source support and reproducibility cannot justify a freeze.

## C. Assurance metrics scorecard

All six assessments below were made **20 November 2026** on the local specification and artifacts identified in section D. No historical market evaluation period or empirical performance series exists. The metric-specific scope and fixture versions are given in each row. The checklist assigns five Hard Gates and one Quality Target in this phase.

| ID and metric | Classification | Required threshold or interpretation (P 128–133) | Actual measured value, scope and calculation | Evidence and result |
|---|---|---|---|---|
| H1 · Target definitions | Hard Gate | 100% of targets have a formula, unit, target window, and threshold rule | **2/2 selected targets (100%)** against four fields. Continuous range uses a fractional unit, its bound regular session and no event threshold by construction. The binary label uses 0/1, that same session and strict exceedance of the frozen historical rank. | S 202–267, J and the independent calculation below. **PASS** for written definitions. |
| H2 · Forecast cutoff | Hard Gate | One explicit cutoff with timezone and after-hours rule | One explicit origin, 18:00 America/New_York, with inclusive usability and a before-open delivery deadline. Tested clock boundaries, DST and early closes. | D owner decisions, configs and T pilot/schedule checks. **PASS.** |
| H3 · Target reproducibility | Hard Gate | Same input snapshot and config produce identical labels | **Project agreement not measurable.** The two calculation routes agreed on both complete synthetic vintages and on the null result with 59 slots. No project input snapshot/config pair exists for an independent raw-to-label comparison. | S 238, 256–317, D 93 and T 173. **NOT MEASURED** for the source-backed target. C4 specifies the test. |
| H4 · Universe definition | Hard Gate | 100% of initial tickers have a documented inclusion rule | 2/2 initial tickers (100%) have selection reasons, dated SEC issue identity, a common eligibility policy and a prospective effective interval. | D owner decisions, configs and T pilot/schedule checks. **PASS.** |
| H5 · Evaluation plan | Hard Gate | Chronological split and metrics documented before model selection | One prospective schedule bound by hash for both issues. The validator recomputed 60 warm-up sessions and five 40-date blocks with prespecified fit instants and a fixed terminal test. | D owner decisions, configs and T pilot/schedule checks. **PASS.** |
| Q1 · Open decisions | Quality Target | Every unresolved decision has an owner, next action, and due milestone | **7/7 original IDs explicitly marked UNRESOLVED** have the three items across D's original entries and dated crosswalk. PROD-06 and PROD-07 have owner disposition/approval at freeze or before release use, UNIV-04 and TIME-01 have owner/data evidence at sign-off, DATA-01 has data/reviewer sample verification, EVAL-06 has owner/evaluation registration before the relevant claim, and CONS-02 consolidates the sign-off conditions. Also checked pending proposed choices against D 75–96. | D 12–13, 24, 32, 48, 61, 69, 75–96. **PASS** for tracking. Roles and lifecycle milestones satisfy the stated target. No exception invoked. |

No model loss, discrimination, calibration, news uplift, production delivery or robustness metric was measured. Those are later-phase results. Phase 0 requires a defensible protocol to measure them.

## D. Technical and methodological findings

### Executed checks and independent reproduction

The audit ran the following commands in the project root with Python 3.11.9, jsonschema 4.26.0 and tzdata 2026.3.

```powershell
python -B scripts/check_phase0.py
python -B scripts/validate_skills.py
```

Before the owner follow-up, the first run passed nine test groups and checked 84 local links and anchors, 34 Phase 0 tables, 30 decision IDs, 12 prior findings and 15 prior audit gates. The second passed eight skills and eight routing scenarios. The latter establishes that the repository's skill pack is consistent. It does not measure forecast validity.

For an independent target check, the audit created an in-memory SQLite table of 60 completed session ordinals. Every low was 100. Highs were 102 on 53 sessions, 104 on one, and 106 on six. A later revision changed 104 to 110 at logical time 6. Two additional rows at ordinals 60 and 61 represented the target and future. For each read, the query retained only ordinals 0–59 and the latest available revision for each ordinal. For each candidate fraction, it counted values strictly below and at or below it by integer cross-multiplication. Rank 54 satisfies `count_below < 54 <= count_at_or_below`. This procedure is independent of the Python checker's sorting implementation.

| Fixture | Python and independent SQL result |
|---|---|
| Read at time 5 | Threshold 1/25. A target range of 0.05 gives event 1. Equality gives 0. |
| Read at time 6 | Threshold 3/50. The same 0.05 target gives event 0. Equality gives 0. |
| Remove a prior slot and retain future rows | SQL returns no threshold with 59 valid slots. The repository fixture independently verifies a null result with a missing slot and older history available. |

The result establishes exact arithmetic and the importance of the origin vintage. It does not establish the price-eligibility flags of a particular feed or agreement by two developers on real raw records.

### Evidence affecting the verdict

1. **Population and as-of selection.** Eligibility is keyed to stable issue identity, effective interval and approval knowledge. A renamed security can retain history. A new issue reusing its ticker cannot. The admission policy distinguishes a roster member with missing output from an ineligible name. The dated two-issue roster establishes prospective selection. Its price coverage is unmeasured. Earlier calendar splits would still evaluate the wrong population if today's watchlist were projected backward. [Membership policy](../../docs/phase-0/PHASE_0_SPEC.md#membership-dates-and-reproducibility)
2. **Clocks, chronology and leakage.** T 119 and 147 exercise strict actual-open ordering, missing calendar evidence, later cancellation and an intervening reinstated session. T 119 also excludes records when any eligibility timestamp is late. The fixture's 26 November 2026 NYSE holiday and scheduled 13:00 Eastern close on 27 November agree with NYSE's published schedule, inspected 20 November. The future date in the illustrative JSON is a scheduled scenario. No project receipt times or historical notice vintages were available to validate it as a delivery or historical replay. [NYSE holiday and trading-hours schedule](https://www.nyse.com/trade/hours-calendars)
3. **Target and missingness.** A session with prices 100, 105, 100 has a 5% range and zero open-to-close return. A session fixed at 100 after a preceding close of 90 has zero range and a positive close-to-close magnitude. The proposed quantity therefore fits regular-session excursion. Both outputs are conditional on a measurable traded range at the declared vintage. Structural no-trade and feed failure have different meanings. Raw consolidated extrema, auctions, corrections, action identity, feed coverage and the close-plus-24-hour vintage remain unverified. [Target and adoption conditions](../../docs/phase-0/PHASE_0_SPEC.md#data-feasibility-and-conditions-for-adoption)
4. **Traceability, errors and recovery.** Draft 0.1.0 carries timing policy, target definition, universe, calendar, input and model IDs. Withheld estimates are null with an output-specific reason. T 209, 246 and 274 check impossible dates, abstention disguised as zero, out-of-range probability, timing, stale/late input, and missing, duplicate or conflicting outcome joins. The full origin and vintage give the intended two matches where the shorter join gives four. Retries must preserve the as-issued binding, cancelled targets retain null outcomes, and later corrections have separate vintages. The example IDs are illustrative. There is no real retry or registry trace and no verified end-to-end full/partial pair. [Output validation](../../docs/phase-0/PHASE_0_SPEC.md#validation-and-compatibility)
5. **Evaluation and claims.** A conditional mean of relative range supports squared loss and RMSE in range units. Brier and log loss score issued probabilities. AP and ROC-AUC assess ranking, while reliability bins and calibration diagnostics assess probability accuracy. Single-class discrimination is withheld. The date-weighted Brier claim is limited when the comparator uses pooled row prevalence. Date-grouped validation, inner calibration maturity and a matched market-only baseline before any incremental news claim are specified. The holdout dates are fixed. No real fit or test-access log exists. No empirical performance claim was found in the inspected Phase 0 material. [Evaluation protocol](../../docs/phase-0/PHASE_0_SPEC.md#evaluation-protocol-before-training)
6. **Security, licensing and provenance.** The inventory included hidden and ignored local paths. The ignore rules cover common credential files and downloaded data. A filename-only working-copy signature scan for common private-key headers, GitHub tokens and AWS access-key ID formats produced zero matching files. No credential values were printed. This limited scan cannot certify arbitrary secrets, public commit history, or rights to future source data. Provider descriptions in S 229–238 cite documentation. No entitlement, permitted-use record, raw project sample or verified external account was available for inspection. Git status returned “not a git repository”. A search of installed GitHub repositories for `market-pulse` returned no matches. The issue tracker and remote sign-offs therefore remain unverified. [Shared operating rules](../../CONTEXT.md)
7. **Dependencies, workarounds and scope.** Phase 0 has no predecessor. The prior red-team fixes for the scoring join, reinstatement, observability, calibration maturity and shortlist selection have corresponding written rules or fixture evidence. The dated decision log and configs establish B and the actual watchlist. The example JSON retains illustrative IDs and values. No earlier approved version, silently promoted workaround, advanced NLP implementation, trading integration or deployment was identified. If the owner changes the population, cutoff or target after registration, version the affected contract and repeat its checks before comparisons. [Prior audit and entry conditions](../../docs/phase-0/PHASE_0_AUDIT.md#conditions-for-starting-phase-1)

### Identity of the reviewed artifacts

The SHA-256 values below identify the original audit snapshot before the owner follow-up. Current policy and schedule digests appear in the new configs. They identify file contents and convey no authorship or approval.

| File relative to project root | SHA-256 |
|---|---|
| `MarketPulse_Phase_Checklist_and_Assurance_Plan.md` | `268d8cf1a154f5caa7288eb5782a9085f8de9dac0d1b357c902f8342bceb913d` |
| `MarketPulse_Project_Guide.md` | `23b58e144728f416dd976444f0cda8b58932eaaa39c8e6dc1b3d39ad10f96dcc` |
| `docs/phase-0/PHASE_0_SPEC.md` | `a9d1b3dbd466fc00dde19ee42eb1cc2de6dfd3981b6eb562a1c0292860477aab` |
| `docs/phase-0/DECISION_LOG.md` | `22673034ce2d21ba43bc5a552ae561861b1ab6da78835136d34174d16f794f34` |
| `docs/phase-0/PHASE_0_AUDIT.md` | `d0a3b0bc8fc609864e6f184afc43bcb0302d920acd0d9f873e171f60c9bd4930` |
| `docs/forecast-output.schema.json` | `708e1289f0a157fcad74a1f1b54042d77841c32fa428c11c2cec376e2862827a` |
| `docs/forecast-output.example.json` | `58037053fcc2328d7f1dc4c1ced3a2f23acad72759b5a003a9a6c5169d04bcc5` |
| `scripts/check_phase0.py` | `d2c13bdced2a6f966a78d7befacc0804e66eeb3073031f05cf1b7128e0cdf2d1` |
| `scripts/validate_skills.py` | `abeeb397e7f27604156f81be0e751f7f20a7bf15c4eff82dffa26bdf177f7fc6` |

## E. Evidence requested in the original audit

The original requests below record the reasons for escalation. C1, C2 and the calendar lock in C6 now have evidence. The latest sign-off in section G and the linked red-team audit govern remaining work.

| Missing record or measurement | Consequence | How to obtain it |
|---|---|---|
| Dated approval of user, scope, target interpretation and report | The intended population and decision remain proposals. | Request the owner dispositions in C1 and record their effective dates. |
| Dated initial eligibility denominator | Membership coverage and historical selection bias cannot be measured. | Supply the approved roster or screen with entry, exit, stable identity and knowledge-time evidence under C2. |
| Selected timing policy, feed receipts and versioned venue notices | Origin eligibility and schedule reconstruction cannot be verified for an actual issue. | Produce ordinary-day and early-close evidence and the signed timing decision under C3. |
| Permitted market sample and mappings | Real label agreement, correction lag, entitlement, and auction/session coverage are unmeasured. | Obtain a permitted, bounded read-only sample, terms and vintages under C4. |
| Retrievable profile, threshold and output records | The wire can be validated syntactically. A real estimate and partial abstention cannot be independently reconstructed. | Resolve the evidence for the two cases under C5. |
| Dated split manifest and protected test | Future evaluation cannot be tied to one prespecified trial. | Register actual or prospective dates, fit cutoffs and lock evidence under C6. |
| Identified Git repository and accessible history | Commit, public-history credential exposure and issue-tracker records remain unverified. | Provide the repository identity or confirm retention outside Git; pursue C7 as applicable. |

## F. Corrective action plan

**20 November follow-up.** C1 and C2 are closed for this research pilot. C3 policy and published notices are verified, feed readiness remains open. C4 is blocked on a permitted 60+1 snapshot. C5 policy and fixtures pass, real full/partial replay is blocked. C6 is closed for prospective descriptive evaluation. C7 remains a workspace provenance limitation. C8 awaits the real replay and sign-off. The table preserves the original action and acceptance test.

These are separate follow-up tasks. The audit made no changes to code, checkboxes, methodology or decisions. The severity column describes this review's findings. The progression column identifies the effect of each on Phase 0.

| ID and severity | Required correction and components | Owner and dependencies | Recommended verification and progression effect |
|---|---|---|---|
| C1 · High · Product adoption | Record the baseline persona, decision, monitoring versus discovery, minimum report, delivery need, and acceptance of the observable-session risk/event meaning. Record the release role of news, shortlist and fitted calibration or explicitly defer their claims. Components: D PROD-02–07, LABEL-01–03, OUT-01 and S product/target sections. | Product owner. Needs an intended review workflow and understanding of the conditional outputs. Informs C2–C6. | Inspect the dated disposition and have the owner interpret a high-range/low-event case and an unavailable estimate. **Blocks** the intended baseline. Optional extensions may remain deferred. |
| C2 · High · Initial universe | Register one dated initial roster or an approved screen, including per-issue admission basis, status, aliases, dates, knowledge timestamps and sector/coverage policy. Components: UNIV-01–04, universe config or versioned roster. | Product owner and data lead. Depends on scope and permitted identity evidence. | Enumerate the full denominator and verify inclusion evidence for every initial issue. Replay an entry, exit and rename/reused symbol. Bound any historical claim to dated membership. **Blocks.** |
| C3 · High · Single origin | Select one time, market timezone, inclusive availability boundary, delivery deadline and reinstatement policy. Bind the actual venue/calendar, timezone release and as-known notices. Components: TIME-01–04 and forecast policy/config. | Owner and data lead. Needs delivery requirements and receipt/coverage samples for the intended market feed. | Replay both candidate clocks on the same ordinary and early-close fixtures, exact/late inputs, holiday, DST and exceptional change. Prove the chosen cutoff and as-of target binding with retained evidence. **Blocks.** |
| C4 · High · Target, source access and rights | Confirm permitted use and retain a versioned sample with 60 history sessions plus a target. Supply tape/condition and action mapping, completeness, revision order, usability and scoring vintage. Components: DATA-01, LABEL-01–05, source-access audit and manifest. | Data lead and independent reviewer, with owner approval of meaning. Depends on intended issues, clock and lawful access. | Reproduce high/low, threshold and event independently from the same raw snapshot/config. Inspect normal/early close, auction versus extended hours, split, halt/no trade and late correction. A read-only arithmetic replay suffices. **Blocks.** |
| C5 · High · Usable output and abstention | Adopt the initial output contract and resolve the registered identity, calendar, universe, required market inputs, freshness, threshold, target and predictor versions. Components: OUT-01, issuance registry and per-output profiles. | Product owner, data and evaluation leads. Depends on C1–C4. | Reconstruct one full and one partially unavailable record on permitted inputs. Verify origin-plus-vintage match, null reasons, cutoff ordering and retry identity. **Blocks baseline sign-off.** |
| C6 · High · Locked evaluation | Register the chronological trial span, warm-up, union of target dates, folds, fit cutoffs, label maturity rules, terminal test and manifest hash. Specify calibration use and claims/guardrails that apply. Components: EVAL-01–06 and split manifest. | Evaluation lead and owner. Needs bounded population/timing and development coverage or a prospective date plan. | Confirm each target date is wholly in one block, every fit uses only mature labels, and new history cannot move the terminal test. Review the lock before outcome inspection or model selection. **Blocks.** |
| C7 · Medium · Repository provenance | Establish the source repository, commit and issue-tracker access, or document the authoritative archive and any public-history limitation. Components: reproducibility record, source-control history, security review. | Repository owner. Needs an identified repository or archival provenance. | Run Git status and a history-aware secret/licensed-data review on the authoritative source where applicable. **Public-history assurance remains open.** This is a project-wide evidence limitation, not an additional numerical Phase 0 hard gate. |
| C8 · High · Gate sign-off | Attach the evidence index and dated dispositions, rerun both validators, independently review the outstanding real-data checks and record the owner's progression decision. Components: D, A and the phase sign-off. | Independent reviewer and product owner after C1–C6, with C7's scope recorded. | Recalculate every scorecard row. Advance only after all applicable hard gates pass and any nonblocking exception is explicitly accepted with owner and milestone. **Blocks.** |

## G. Phase sign-off record

| Checklist sign-off field | Audit record |
|---|---|
| Phase number and name | Phase 0 — Freeze the problem specification |
| Review date | 20 November 2026, Asia/Jakarta |
| Code commit | Unavailable in this working copy. File identities appear in section D. |
| Data version / snapshot | No project market-data snapshot available. Synthetic fixtures and schema/example hashes above. |
| Feature version | No registered feature version or production feature snapshot. |
| Label version | mp-relative-range-event-v1, adopted for the pilot. Real field mapping is unverified. |
| Model version (if applicable) | Not applicable. The example model ID is illustrative. |
| Evaluation period | Prospective terminal block 18 October–13 December 2027. No assessment has run. |
| Implementation checklist complete | 14/15 planning items verified. B08 requires an available source that supports the target. |
| Audit checklist complete | 4/7 verified. A01–03 need real price, session and timing evidence. |
| Hard gates passed | 4 of 5 pass. H3 remains unmeasured. |
| Quality targets met or exceptions documented | Yes for decision tracking, Q1. |
| Evidence folder/report | This report, sections B–F, and the linked repository inputs. |
| Known issues | L-01 raw-to-label replay and O-02 full/partial replay. C7 repository history is unavailable. |
| Accepted exceptions and rationale | No owner-approved exception clearing a hard gate was found. E-04 limits the pooled-comparator claim. |
| Follow-up actions | C3 market receipts, C4 source and label replay, C5 output replay, C8 sign-off. C7 is a separate provenance limitation. |
| Decision | **FAIL. Phase 1 is not authorized.** |
| Reviewer | Codex working-copy review. The owner approved the pilot policies. Phase progression has no sign-off. |

**Next Phase 0 task.** Obtain a permitted read-only CAT or KO sample covering 60 history sessions plus a target with contemporaneous availability evidence, then independently replay the target and output records. The public NYSE sample index supplied two consolidated trade dates. The owner confirmed no existing price file or subscription.
