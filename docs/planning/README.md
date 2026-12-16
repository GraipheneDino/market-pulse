# MarketPulse v2.0 planning pack

Prepared 2026-12-16 from [PRD v2.0](../../PRD.md) and an inspection of the repository as it exists on that date. These documents are planning artifacts. No production code has been written against them.

| # | Document | Purpose |
|---|---|---|
| 1 | [PRD audit](01_PRD_AUDIT.md) | Contradictions, ambiguities, gaps, unverified assumptions, repository-state findings |
| 2 | [Architecture](02_ARCHITECTURE.md) | Components, responsibilities, interfaces, acceptance criteria |
| 3 | [Repository structure](03_REPOSITORY_STRUCTURE.md) | Layout and conventions |
| 4 | [Data feasibility plan](04_DATA_FEASIBILITY_PLAN.md) | FNSPID audit methodology and operational-provider evaluation |
| 5 | [Research implementation plan](05_RESEARCH_IMPLEMENTATION_PLAN.md) | Targets, baselines, metrics, tests, calibration, shift |
| 6 | [Risk register](06_RISK_REGISTER.md) | Ranked risks with triggers and mitigations |
| 7 | [Decision log](../decisions/DECISION_LOG.md) | Every open and proposed decision |
| 8 | [Implementation checklist](07_IMPLEMENTATION_CHECKLIST.md) | Phase-by-phase tasks, prerequisites and gates |

## Status vocabulary

Every claim or choice in this pack carries one of these tags. The vocabulary extends the one in [CONTEXT.md](../../CONTEXT.md).

| Tag | Meaning |
|---|---|
| **REQ** | Confirmed requirement stated in PRD v2.0 (section cited) |
| **VERIFIED** | Observed directly, with the command or source and access date recorded |
| **ACCEPTED** | Decided by the project owner and recorded in the decision log |
| **PROPOSED** | Recommendation awaiting owner acceptance. Not frozen. |
| **PROVISIONAL** | Working assumption that lets dependent work proceed. Must be revisited at a named gate. |
| **UNRESOLVED** | Open question. Dependent work must not start. |

Nothing in this pack is ACCEPTED yet except what the PRD states as a requirement.
