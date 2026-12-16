---
name: delegate
description: Decompose substantial MarketPulse work into independent, bounded workstreams for parallel agents or contributors. Use when multiple deliverables can progress independently without conflicting edits.
---

# Delegate

## Mission

Increase throughput without losing integration control, scientific consistency, or accountability.

## When to delegate

Delegate only when work can be separated by deliverable, evidence source, subsystem, or review role. Keep tightly coupled debugging and ambiguous design decisions with one lead until interfaces are clear.

## Decomposition protocol

1. Define one parent objective and measurable completion criteria.
2. Inspect repository structure and identify shared files or dependencies.
3. Split into tasks with:
   - one owner
   - bounded scope
   - input artifacts
   - output artifact or interface
   - acceptance tests
   - explicit non-goals
4. Identify dependencies and order tasks in a DAG.
5. Assign independent tasks in parallel; serialize tasks that edit the same files or depend on unsettled contracts.
6. Require each delegate to report evidence, not just a completion claim.
7. Integrate outputs in a clean branch or isolated worktree where available.
8. Run cross-workstream integration tests and resolve conflicts.
9. Have a non-implementing reviewer inspect the integrated result.

## Good MarketPulse workstream boundaries

- provider feasibility and licensing research
- market-data adapter implementation
- news-data adapter implementation
- data-quality and timestamp audit
- target/feature contract review
- baseline model implementation
- evaluation harness review
- dashboard/API implementation after interface freeze
- documentation and reproducibility review

## Delegation contract

Every assignment must include:

```markdown
Task ID:
Objective:
Context / source of truth:
Inputs:
Files allowed to change:
Files not to change:
Deliverable:
Acceptance criteria:
Tests / evidence required:
Dependencies:
Risks and escalation triggers:
```

## Integration rules

- Freeze schemas and interfaces before parallel implementation.
- Never let multiple agents independently redefine target semantics, ticker universe, prediction cutoff, or metric definitions.
- Delegates must not invent missing project decisions. Raise them as blockers.
- Do not accept "implemented" without changed files, tests, and outputs.
- The lead agent owns final integration, audit, and user-facing status.
