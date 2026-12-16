# MarketPulse Agent Skills

A repository-local skill pack for building, researching, validating, documenting, and reviewing MarketPulse.

## Phase 0 specification

The [canonical specification](docs/phase-0/PHASE_0_SPEC.md) defines the forecasting task and marks the working choices. The [decision log](docs/phase-0/DECISION_LOG.md) records their history, and the [audit](docs/phase-0/PHASE_0_AUDIT.md) tracks evidence and open gates.

As of 29 November 2026, 18 of 22 Phase 0 tasks are verified. The remaining four depend on a permitted point-in-time CAT or KO sample. [Phase 0 review](reports/audits/PHASE_0_REVIEW_2026-11-29.md) · [Source audit](docs/DATA_SOURCE_AUDIT.md) · [Phase 1 kickoff](docs/phase-0/PHASE_1_HANDOFF.md)

## Install

Copy the `.agents/` directory into the root of the MarketPulse repository. The resulting layout is:

```text
MarketPulse/
└── .agents/
    └── skills/
        ├── build-skills/
        ├── deep-research/
        ├── delegate/
        ├── please-no-more-slop/
        ├── ponytail/
        ├── problem-solving/
        ├── readme-maestro/
        └── science-review/
```

The skills use the common `SKILL.md` convention: YAML frontmatter with `name` and `description`, followed by operational instructions. Skill discovery and invocation depend on the agent host. These files provide instructions; they do not themselves grant tools, permissions, or autonomous execution.

## Skill map

| Skill | Purpose |
|---|---|
| `ponytail` | Main MarketPulse routing and project operating rules |
| `deep-research` | Evidence-led research on data, markets, methods, and feasibility |
| `problem-solving` | Debugging, root-cause analysis, and technical decisions |
| `delegate` | Safe decomposition into independent workstreams |
| `science-review` | Statistical, ML, and empirical validity review |
| `please-no-more-slop` | Anti-handwaving quality gate for claims, code, metrics, and reports |
| `readme-maestro` | README, docs, and reproducibility documentation |
| `build-skills` | Maintain and test this skill system |

## Recommended routing

Start with `ponytail` for substantial MarketPulse work. It routes to one or more specialist skills. For a narrow task, invoke the specialist directly.

- Research a data provider, paper, model, or method: `deep-research`
- Diagnose a failing pipeline or model: `problem-solving`
- Review labels, validation, calibration, or claims: `science-review`
- Break a large task into parallel tasks: `delegate`
- Review work for unsupported claims or superficial completion: `please-no-more-slop`
- Write project documentation: `readme-maestro`
- Add or revise skills: `build-skills`

## Project invariants

1. MarketPulse is a news-driven US-equities risk-intelligence project.
2. The prediction horizon is the next regular US equity session.
3. The pilot estimates the next regular session’s relative high–low range and the probability of `vol_event_nextday`, conditional on observing a qualifying traded range.
4. Use historical market data and financial news, with point-in-time availability respected.
5. No look-ahead leakage. A feature is usable only if it would have been available at the prediction timestamp.
6. Evaluate chronologically. Never use random row splits as the primary estimate of future performance.
7. Compare against simple, relevant baselines before claiming model value.
8. Report calibration and uncertainty for probabilities; do not treat a score as a calibrated probability without evidence.
9. Measure robustness across time, volatility regimes, and distribution shifts.
10. Preserve unknowns as unknowns. Never invent benchmark results, dataset coverage, API access, or implementation status.

## Suggested repository additions

```text
docs/
  project-specification.md
  data-dictionary.md
  experiment-protocol.md
  model-card.md
  risk-register.md
  assurance-dashboard.md
research/
  source-notes/
  literature/
experiments/
  configs/
  reports/
```

## Definition of done

A task is complete only when its requested artifact exists, its checks have actually run where applicable, results are recorded, known limitations are explicit, and the relevant specialist review has passed. A plan to run a test is not evidence that it passed.

## Validate the skill pack

Run the repository validator after adding or changing a skill:

```powershell
python scripts/validate_skills.py
```

The validator checks skill discovery structure, YAML frontmatter, folder/name consistency, local Markdown links, README coverage, routing-test references, and the canonical target wording.

## Graphify

Graphify is an optional repository-analysis skill. Verify its Python package and invoke its command through the repository launcher:

```powershell
python -c "import graphify"
scripts\graphify.cmd --help
```

Install or refresh the Codex skill with `python -m graphify install --platform codex`. The launcher uses `python -m graphify`, which also works on Windows systems that block Python-generated executable shims.
