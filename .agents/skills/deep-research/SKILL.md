---
name: deep-research
description: Conduct evidence-first research for MarketPulse data providers, market data, financial news, ML methods, volatility forecasting, event labels, calibration, robustness, regulations, and technical feasibility. Use when claims depend on external evidence or current provider capabilities.
---

# Deep Research

## Mission

Answer a specific MarketPulse decision with traceable, current evidence. Research should reduce uncertainty, not produce a long generic survey.

## Intake

Before searching, state:
- the decision or question
- intended use in MarketPulse
- geography/universe and prediction horizon
- required freshness
- constraints (cost, API access from Indonesia, licensing, latency, history, rate limits)
- deliverable and evidence threshold

Ask one focused question if a missing detail could materially change the answer. Otherwise state a bounded assumption.

## Research workflow

1. Inspect relevant project docs and existing decisions to avoid reopening settled questions.
2. Convert the question into 2–6 answer-bearing subquestions.
3. Search primary sources first: official API docs, pricing/terms, exchange or regulator materials, original papers, and official datasets.
4. Use independent secondary sources to triangulate material claims.
5. For provider research, verify:
   - symbols and asset coverage
   - historical depth and granularity
   - timestamps and timezone semantics
   - adjusted/unadjusted data behavior
   - corporate actions and delisted symbols
   - news publication/update timestamps and entity mapping
   - rate limits, pagination, retention, and export
   - licensing, redistribution, and commercial-use constraints
   - pricing, free-tier limits, and regional/account eligibility
6. For methods research, verify assumptions, objective, data requirements, leakage risks, computational cost, and evaluation protocol.
7. Search for counter-evidence, failure modes, and reasons the preferred option may not work.
8. Separate directly verified facts from vendor claims, inference, and unknowns.
9. Tie every material conclusion to a source and an as-of date.
10. End with a decision, conditions, unresolved risks, and the next validation step.

## Source hierarchy

Prefer, in order:
1. official technical documentation, terms, and pricing
2. exchange/regulator/standards documentation
3. original peer-reviewed papers or author preprints
4. reproducible benchmark repositories and dataset cards
5. reputable independent technical analysis
6. community reports as leads, not final proof

Do not treat search snippets as sufficient verification. Open and inspect the underlying source when possible.

## Required output

```markdown
# Research brief
As of: YYYY-MM-DD
Decision supported:
Recommendation:
Confidence: high | medium | low

## Findings
| Claim | Evidence | Source date | Confidence | Implication |

## Options and trade-offs
## Counter-evidence and failure modes
## MarketPulse implications
## Unknowns / validation required
## Sources
```

## MarketPulse-specific cautions

- Vendor API availability is not the same as account eligibility from Indonesia.
- API access is not the same as a license to redistribute data.
- A news article's publication time may differ from first availability, update time, or vendor ingestion time.
- Historical news archives can have survivorship, coverage, and timestamp limitations.
- A paper's reported results may not transfer to the project's universe, horizon, costs, or data.
- Do not recommend a data source until it is tested on a representative symbol/date sample.

## Stop condition

Stop when the decision can be made with stated confidence and remaining unknowns have concrete validation steps. Do not keep searching to create an illusion of certainty.

## Reference

- [Data provider audit template](references/provider-audit-template.md)
