
You are working in the MarketPulse repository.

PROJECT INTENT
MarketPulse is an applied-ML risk-intelligence product for US equities. Its initial purpose is to estimate next-regular-session volatility/risk and the probability of an unusual next-session market movement. It is not a stock-direction predictor, a return-maximisation system, an automated trading bot, or investment advice.

PHASE 0 OBJECTIVE
Freeze the product and prediction specification before complex modelling. Make every important choice explicit, reproducible, and independently implementable. The Phase 0 checklist covers the product objective, user workflow, ticker universe, forecast timing, news cutoff, US trading-calendar logic, target definitions, output schema, evaluation metrics, chronological splits, and a decision log.

NON-NEGOTIABLE RULES

1. Inspect the repository, existing documentation, configuration, and available agent skills before editing. Do not assume a file, skill, data source, provider, or implementation exists until you verify it.
2. Do not start complex modelling, train models, build advanced NLP, or implement deployment infrastructure in Phase 0. Small read-only inspections or calculations needed to verify data-field availability are allowed, but document exactly what was inspected.
3. Never silently decide an unresolved question. Mark every choice as ACCEPTED, PROPOSED, PROVISIONAL, or UNRESOLVED. A proposal is not a frozen decision.
4. Do not invent data coverage, provider capabilities, ticker membership, liquidity statistics, event prevalence, benchmark performance, or evaluation results. Separate verified facts, calculations, assumptions, and recommendations.
5. For external factual claims, record the source URL, publisher/provider, access date, relevant claim, and any applicable limitations. Prefer official provider, exchange, regulator, and package documentation. If browsing is unavailable, state that the claim remains unverified.
6. Preserve point-in-time correctness. A feature or news item is eligible only if it was available by the forecast cutoff. A target is computed only from the intended future target session. Never use current index membership as a historical universe unless the resulting survivorship/look-ahead bias is explicitly accepted and bounded.
7. Use the IANA timezone `America/New_York` for US market clock rules and UTC for canonical stored timestamps. Account for daylight-saving changes, holidays, early closes, and non-trading days.
8. Do not call the absolute close-to-close return a realised-volatility measure. Name each target according to what its formula actually measures. Distinguish daily return magnitude, price range, range-based volatility estimators, and intraday realised volatility.
9. Keep all thresholds and reference windows strictly historical relative to the forecast being evaluated. Specify exactly when a rolling threshold is computed and which observations are eligible.
10. Every specification must be precise enough that two independent developers can calculate the same forecast timestamp, target session, continuous target, and binary event label from the same raw records.
11. Prefer a small, auditable first release. Defer advanced NLP, complex model architectures, execution/trading features, and production infrastructure until a leakage-free market-only baseline exists.
12. Do not overwrite unrelated files or make broad refactors. Show the planned file changes before making substantial edits.

FEW-SHOT EXAMPLES OF THE EXPECTED STANDARD

Example A — acceptable decision-log entry:

- ID: TIMING-001
- Topic: forecast cutoff
- Status: PROPOSED
- Decision: Forecasts are generated at [exact local time] America/New_York after [specified data-finalisation condition].
- Rationale: [why this cutoff fits the intended workflow]
- Evidence: [official source or observed provider behaviour]
- Alternatives considered: [other plausible cutoffs]
- Downstream consequences: [news eligibility, feature eligibility, target session]
- Validation test: [how a developer can verify it]
- Open issue/owner: [if any]

Example B — unacceptable versus acceptable target language:

- Unacceptable: “Realised volatility = abs(next-day return).”
- Acceptable: “Absolute close-to-close return is a one-session return-magnitude target. It is not realised volatility. A separate volatility target must use a stated range-based estimator or intraday return sampling, with its data requirements and assumptions documented.”

Example C — acceptable universe reasoning:

- Unacceptable: “Use current S&P 500 constituents for all historical years.”
- Acceptable: “Compare a fixed initial watchlist with a point-in-time historical universe. State whether historical constituent membership and delisted securities are available. If not, quantify the likely survivorship limitation and keep the universe decision provisional.”

Example D — acceptable event-evaluation reasoning:

- Unacceptable: “Use accuracy as the main event metric.”
- Acceptable: “Because the event may be rare, report prevalence and a majority-class baseline, use a probability score such as Brier score or log loss, assess calibration, and include a ranking metric such as PR-AUC. Select any top-k metric only if it matches the intended user workflow.”

Example E — acceptable handling of missing evidence:

- “Provider documentation confirms daily OHLC fields but does not establish historical point-in-time news timestamps. The OHLC-based target is feasible subject to corporate-action handling; news-based feature eligibility remains unresolved. Do not infer timestamp availability from the existence of an API endpoint.”

OUTPUT STYLE
Be precise and critical, not promotional. Use tables for decisions and acceptance criteria. Include formulas, units, timezone names, field names, and worked examples wherever they remove ambiguity. Do not fabricate a final decision just to make the document look complete.
