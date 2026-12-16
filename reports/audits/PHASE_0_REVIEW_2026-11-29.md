# MarketPulse Phase 0 review and Phase 1 handoff

**29 November 2026 · Asia/Jakarta · Exit decision: FAIL**

The CAT/KO pilot has an adopted prediction contract. **18 of 22 Phase 0 tasks are verified. Four of five hard gates pass.** The remaining gate asks whether two implementations produce the same labels from market records that were actually available at the specified times. The workspace yielded zero qualifying source snapshots and zero source-backed forecasts. Real agreement, coverage and cutoff compliance therefore have no measured rate. Provider qualification can start with the bounded access work below. Formal Phase 1 progression still requires the Phase 0 replay and sign-off. [Execution checklist](../../MarketPulse_Phase_Checklist_and_Assurance_Plan.md) · [Decision log](../../docs/phase-0/DECISION_LOG.md) · [Phase 1 kickoff](../../docs/phase-0/PHASE_1_HANDOFF.md)

## What the analyst would receive

An equity analyst reviews two prospectively nominated NYSE common stocks, Caterpillar (CAT) and Coca-Cola (KO), before the next regular open. The analyst sees the expected size of that session's traded range and the probability of an unusually wide range for that issue. Both estimates are conditional on an observable traded session. The roster began at the 20 November 2026 origin. Pre-entry price history can supply an issue’s lookback. Historical watchlist membership begins at the recorded entry. [Specification](../../docs/phase-0/PHASE_0_SPEC.md) · [Roster and issue identifiers](../../configs/universe.yaml)

At **18:00 America/New_York** on each regular origin session, including early closes, freeze all inputs that are usable by that instant. Deliver strictly before the next bound regular open. For its first scoring vintage, read the target session at its actual close plus 24 elapsed hours. The continuous outcome is `(H − L) / L` for eligible consolidated regular-session trades, in fractions of the session low. The binary outcome is 1 when this range strictly exceeds the 54th smallest of the issue’s 60 consecutive qualifying prior ranges. A tie is 0. A missing history slot makes the event unknown even when the target range can be measured. [Forecast policy](../../configs/forecast.yaml) · [Exact label rules](../../docs/phase-0/PHASE_0_SPEC.md#independent-implementation-contract)

## Requirement-by-requirement review

The IDs match the previous completion audit. Each row below accounts for one of the 15 planning or seven audit checkboxes. A partial row stays unchecked. [Checklist wording](../../MarketPulse_Phase_Checklist_and_Assurance_Plan.md#phase-0--freeze-the-problem-specification) · [Prior audit with original wording](PHASE_0_COMPLETION_AUDIT.md)

| ID | Requirement | Finding on 29 November |
|---|---|---|
| B01 | Objective | Verified. The specification defines two next-session risk estimates for research use. |
| B02 | User and workflow | Verified. The analyst reviews a per-stock report before the next open. |
| B03 | Issue selection and inclusion | Verified. Both roster entries have a stable issue ID, dated filing, listing and individual selection reason. The pilot adopts no liquidity screen or sector quota. Formal sector classifications are unknown. |
| B04 | Universe type | Verified. A fixed prospective watchlist includes both issues irrespective of missing forecasts. |
| B05 | Forecast origin | Verified. One inclusive 18:00 New York cutoff applies on ordinary and early closes. An official close at or after cutoff withholds issuance. |
| B06 | After-hours and pre-market news | Verified. The specification bounds publication, receipt, durable usability and embargo release by the cutoff. Later arrivals wait for a later eligible origin. The pilot is market-only. |
| B07 | Target session | Verified. The as-known venue calendar binds the next scheduled regular session. Actual session checks handle cancellations, intervening sessions, holidays and early closes. |
| B08 | Demonstrable source support for the chosen target | **Partial.** The owner chose relative range. No retained permitted price sample establishes consolidated extrema, auction eligibility and as-of revisions for CAT or KO. |
| B09 | Risk formula and units | Verified. The contract identifies the eligible high, low, USD price basis, denominator, exact arithmetic and missing-data rules. Overnight gaps lie outside its window. |
| B10 | Event formula | Verified. The event uses strict exceedance of the own-issue 54th order statistic from 60 valid consecutive slots. |
| B11 | Threshold update | Verified. Freeze at origin, resolve latest eligible versions, retain missing slots and preserve the threshold across later outcome revisions. |
| B12 | Output and metadata | Verified. Schema 0.1.0 carries timing, issue, policy/version references, per-output status, freshness and missing reasons. The saved example is illustrative. |
| B13 | Evaluation metrics | Verified. Date-weighted squared error/RMSE for range and Brier score for event probability are prespecified alongside MAE, log loss, average precision, ROC-AUC, calibration, prevalence and coverage rules. |
| B14 | Chronological evaluation | Verified. A dated schedule fixes 60 warm-up sessions, five blocks of 40 scheduled sessions, two expanding validation folds and one terminal test. The checker verifies boundaries, fit instants and digests. |
| B15 | Decision history | Verified. Thirty original decision IDs remain traceable. Dated dispositions distinguish adopted policy, required evidence and future product choices. |
| A01 | Independent label calculation | **Partial.** Python and SQL agree in 10/10 normalized fixture cases. Independent reconstruction from the same permitted raw market snapshot has zero eligible cases. |
| A02 | Isolation to the bound target session | **Partial.** Fixtures exercise adjacent sessions, foreign issue/venue rows, auction and extended-hours extremes. Verifying the provider's session and trade-condition mapping requires real executions. |
| A03 | Cutoff before every label outcome | **Partial.** Fixtures reject non-future opens and displaced horizons. No actual origin/outcome pairs have both an evidenced cutoff and confirmed open for the all-row audit. |
| A04 | Universe bias | Verified. The roster records nominations as of inception, retains unavailable attempts and limits conclusions to these two names. |
| A05 | Target-purpose alignment | Verified. A within-session price reversal can produce a positive range even at equal endpoints. This matches the analyst’s intraday movement question. |
| A06 | Metric suitability | Verified. Probability, ranking and reliability have distinct measures with rules for sparse and single-class folds. Losses use matched observations alongside standalone coverage. |
| A07 | Scope review | Verified. Source feasibility and market-only baselines precede news models, alerts, deployment and advanced research. |

The evidence for B01–B11 and A01–A05 is the [pilot specification](../../docs/phase-0/PHASE_0_SPEC.md), [source audit](../../docs/DATA_SOURCE_AUDIT.md) and [fixture checker](../../scripts/check_phase0.py). B12–B15 and A06–A07 also draw on the [schema](../../docs/forecast-output.schema.json), [dated evaluation schedule](../../docs/phase-0/prospective-split-2027-v1.json) and [decision log](../../docs/phase-0/DECISION_LOG.md).

## Assurance and execution evidence

| Assurance item | Result | Evidence and scope |
|---|---|---|
| H1 · Target definitions | Pass | 2/2 outcomes have a formula, unit and window. The event has a threshold rule and the continuous outcome has no threshold. |
| H2 · Forecast cutoff | Pass | One selected clock and explicit eligibility and delivery rules. Source delivery at that clock is still unmeasured. |
| H3 · Target reproducibility | **Unmeasured, blocks exit** | Zero qualifying CAT/KO raw snapshots and zero source-backed comparisons. An agreement percentage would have a zero denominator. |
| H4 · Universe definition | Pass | 2/2 entries have an effective interval, identifiable instrument and inclusion basis. |
| H5 · Evaluation plan | Pass | Both issues share target-date folds. Validation is scheduled for 24 June–19 August and 20 August–15 October 2027. Terminal assessment is reserved for 18 October–13 December 2027. No outcomes have been evaluated. |
| Q1 · Open decisions | Pass | Blocking items name the data lead, independent reviewer, evaluation lead and owner, with evidence due before freeze. Later news, calibration, alert and stronger performance claims have separate decision milestones. |

**Label and replay checks.** The checker compares exact Python fractions against a separately written SQLite integer cross-product calculation. Its 10 normalized scenarios include a revised target, a historical correction usable exactly at cutoff, an unavailable target, retractions, invalid prices and conflicts. On the nominal fixture the frozen threshold was 0.04 and the target range was 0.05, giving event 1. Revising the target to a range of 0.04 gave event 0. Moving the history correction into the origin vintage raised the threshold to 0.06. These results exercise arithmetic and version selection. Provider filtering and actual receipt times require the source replay. [Executable checks](../../scripts/check_phase0.py)

**Public source check.** An HTTPS GET from the development workspace returned HTTP 200 and 9,736 bytes for the NYSE public sample directory. Its consolidated trade filenames cover 1 and 2 July 2026. Zero trade rows were retrieved. The annual calendar notice returned 403 to the direct workspace request and was readable through the separate web reader. A credential-free Alpaca CAT request reached no HTTP response on this host. The source audit records the transport errors and applicable agreement questions. Neither the workspace timezone nor the web-reader location establishes Indonesian network egress. [Probe receipt](phase0-public-source-probe.json) · [Source-by-source findings](../../docs/DATA_SOURCE_AUDIT.md) · [NYSE sample index](https://ftp.nyse.com/Historical%20Data%20Samples/DAILY%20TAQ/)

**Feed timing matters.** NYSE lists typical Daily TAQ trade-file availability at 20:30 Eastern, 2½ hours after the adopted 18:00 origin. The file may help reconcile executions under appropriate terms. An archive or feed demonstrably usable by 18:00 is still needed for issuance. The source audit compares three market candidates and two news candidates, and identifies a dated CAT dividend for a corporate-action check. [NYSE client specification, §1.1.1](https://www.nyse.com/publicdocs/nyse/data/Daily_TAQ_Client_Spec_v4.3.pdf) · [Source audit](../../docs/DATA_SOURCE_AUDIT.md)

## How to clear the gate and start Phase 1

1. **Today, 29 November, the data lead and owner identify an entitled source.** Confirm Indonesia eligibility, data-only access, account-specific feed, internal retention and reviewer access. Record the intended downstream uses and the applicable terms. The handoff includes a bounded probe, the exact information to retain and the actions for a denied or empty response. No provider or spending cap has been adopted. [Phase 1 handoff](../../docs/phase-0/PHASE_1_HANDOFF.md)
2. **Close L-01 with a dated case.** For CAT or KO, use the 60 scheduled XNYS sessions from 2 September through 25 November and the 27 November early-close target if contemporaneous records exist. Independently rebuild the two extrema, continuous outcome, frozen threshold and binary event. Confirm actual venue notices, the cutoff before open and the first scoring vintage. If those past receipts cannot be established, begin prospective collection before the next eligible cutoff, Monday 30 November at 18:00 New York, **Tuesday 1 December at 06:00 WIB**. Record historical values obtained now under their actual receipt time. [Worked dates, session rules and alternatives](../../docs/phase-0/PHASE_1_HANDOFF.md#first-label-and-output-replay)
3. **Close O-02 with two resolvable outputs.** Use one full forecast and one genuine partial abstention. Supply any extra mature training labels required by the event comparator. Resolve issue, calendar, source, threshold, vintage, model and freshness references. Record disagreements, null reasons and timing. Label an offline reconstruction as a replay. The evaluation lead and independent reviewer record their results and the owner signs the gate. [Output validation](../../docs/phase-0/PHASE_0_SPEC.md#validation-and-compatibility)
4. **After a pass, complete Phase 1 provider selection.** Test a market and a news sample from the intended environment. Compare coverage, timestamp provenance, revisions, rate limits, permissions, monthly cost and fallback behavior. Save only permitted evidence and a versioned source selection. The handoff lists each of the seven Phase 1 gates and its acceptance evidence. Keep the prospective trial reservation intact if its activation conditions are missed. [Phase 1 acceptance table](../../docs/phase-0/PHASE_1_HANDOFF.md#phase-1-deliverables-and-acceptance)

## Reproduce this review

Run from the repository root with Python, IANA timezone data and `jsonschema` with date/time format support. The first command checks the contract, example, schedule and fixtures. The second isolates the independent calculation. The third validates the local skill pack.

```powershell
python -B scripts/check_phase0.py
python -B scripts/check_phase0.py PhaseZeroAudit.test_independent_normalized_label_replay
python -B scripts/validate_skills.py
Get-FileHash -Algorithm SHA256 configs/forecast.yaml,configs/universe.yaml,docs/phase-0/prospective-split-2027-v1.json,docs/forecast-output.schema.json,scripts/check_phase0.py
```

The 29 November run passed all **12 Phase 0 test groups**, including all ten independent fixture comparisons. The skill validator passed **eight skills and eight routing scenarios**. The separate 15-row specification review still has 14 passes and one failed exit item, G15. These denominators measure different things from the five phase hard gates. [Specification gate definitions](../../docs/phase-0/PHASE_0_AUDIT.md#phase-0-exit-gate)

| Reviewed artifact | SHA-256 |
|---|---|
| Forecast policy | `bc9bd48ec50c37ca23907d37fee4e2968e665b425a47f8f53bcd65576f243ca6` |
| Roster | `8007ff9b7e99e9c421784de70d261ea29b66752648caa91434e4d12d40c27834` |
| Prospective split | `57bab6e27cde64f6a9c33d7e13fa937f69b5b942e482917026bb7df87b4cfb2d` |
| Output schema | `708e1289f0a157fcad74a1f1b54042d77841c32fa428c11c2cec376e2862827a` |
| Phase 0 checker | `c7877c36a6a6df28077d96a1730e7335917e334df2c658444f13e75f8093a3be` |

**Sign-off record.** Codex working-copy review, 29 November 2026. The working copy has no Git revision. Label version `mp-relative-range-event-v1`, schema `0.1.0`, forecast policy `mp-market-only-1800-v1`. No project price snapshot, feature release, model run or measured evaluation period was available. Planning 14/15, audit 4/7, hard gates 4/5, decision tracking 1/1. No hard-gate exception was accepted. Source-backed reproducibility remains the reason for FAIL. The data lead owns the next evidence submission.
