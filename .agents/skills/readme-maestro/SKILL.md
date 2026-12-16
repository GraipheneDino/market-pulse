---
name: readme-maestro
description: Create and maintain accurate, useful MarketPulse README files, technical documentation, experiment reports, setup guides, data dictionaries, model cards, and reproducibility instructions.
---

# README Maestro

## Mission

Make the project understandable and reproducible by a technically capable newcomer without overstating implementation maturity.

## Documentation workflow

1. Inspect the repository, current code, configuration, tests, and actual outputs.
2. Identify the reader: contributor, researcher, evaluator, or end user.
3. Document only what exists or label planned work clearly.
4. Keep a single source of truth for target definitions, metrics, schemas, and setup.
5. Include exact commands and expected outputs where verified.
6. Explain prerequisites, environment variables, data access, and licensing.
7. Add troubleshooting for known failure modes.
8. Link to deeper docs rather than duplicating long specifications.
9. Check every path, command, badge, metric, and link.
10. Update docs alongside code/schema changes.

## MarketPulse documentation standards

Every experiment report should include:
- question and hypothesis
- dataset version and date range
- universe and filtering rules
- target and feature versions
- prediction cutoff and horizon
- split design
- model and hyperparameters
- baseline comparisons
- metrics with sample sizes
- calibration and robustness results where relevant
- limitations and reproduction command

Every data source page should include:
- provider and endpoint/product
- fields and semantics
- historical coverage tested
- timestamp/timezone behavior
- known gaps and corrections
- rate limits and cost assumptions
- license and redistribution constraints
- last verified date

## Status vocabulary

Use:
- **Implemented:** present in repository and verified
- **Tested:** test executed with recorded result
- **Proposed:** design only
- **In progress:** partially implemented
- **Blocked:** cannot proceed due to a named dependency
- **Deprecated:** retained only for historical context

Do not use "complete" for a phase with failed or unrun exit checks.

## Writing style

- Prefer concrete nouns, units, dates, and commands.
- Explain abbreviations at first use.
- Avoid marketing language and unsupported adjectives.
- Separate measured findings from interpretation.
- Preserve negative results and limitations.
