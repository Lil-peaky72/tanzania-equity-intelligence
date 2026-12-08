# Portfolio Stress Testing Methodology v1

**Status:** Deterministic scenario calculation contract. No market-data ingestion, scenario library, factor model, database persistence, or API endpoint is included.

## Purpose

The engine translates an explicitly supplied set of asset-level simple-return shocks into asset-level and portfolio-level profit/loss. It is deliberately separated from the user interface and from market-data retrieval.

## Formula

For initial portfolio value (V_0), asset weight (w_i), and simple-return shock (s_i):

[
P&L_i = V_0 w_i s_i
]

[
P&L_{portfolio} = sum_i P&L_i
]

[
V_{stress} = V_0 + P&L_{portfolio}
]

[
R_{stress} = rac{P&L_{portfolio}}{V_0}
]

Weights must sum to one. Negative weights are allowed to represent short positions; the engine does not impose a gross-leverage limit. Asset shocks must be finite simple returns and cannot be less than -100%.

## Scenario classification and evidence

- **Historical:** the caller must provide a source reference identifying the evidence for the complete asset shock set. The engine does not claim that an event occurred or reconstruct missing observations.
- **Hypothetical:** the caller must provide analyst assumption notes. These shocks are assumptions, not forecasts or historical facts.

The two types are explicit and never inferred from scenario names.

## Data integrity

- The weight and shock maps must contain exactly the same asset identifiers.
- Missing shocks are rejected; no zero-filling or implicit omission is performed.
- All financial inputs are Decimal values and must be finite.
- Portfolio value must be positive.
- The engine is deterministic and performs no network access, data lookup, persistence, or mutation.
- Outputs retain the scenario classification, source/assumption note, per-asset impacts, and method version.

## Interpretation and limitations

This version is an asset-level shock engine. It does not estimate factor exposures, map macroeconomic shocks to securities, model nonlinear derivatives, reprice bonds, account for liquidity or transaction costs, or estimate probabilities. A macro scenario must first be translated into explicit, defensible asset-level shocks by a separately documented process.

A negative stressed portfolio value is mathematically possible for leveraged exposures; it represents modelled net equity after the specified shocks and is not clipped at zero.

The result is a conditional sensitivity calculation, not a forecast, VaR estimate, expected shortfall estimate, or investment recommendation.


## Framework design reference

The design also draws on the Basel Committee's 2018 *Stress testing principles* as a high-level methodology reference. The principles emphasise clear objectives and governance, documented assumptions and limitations, material risk coverage, sufficiently granular data, and communication of results. They also call for scenarios that consider both historical events and hypothetical future events, with severity and plausibility appropriate to the exercise.

This TEI calculation module is not a bank supervisory stress-testing framework and does not claim Basel compliance. The principles inform future product requirements: scenario narratives, risk-coverage checks, review/versioning, and transparent reporting should be added before describing TEI scenarios as a comprehensive stress-testing programme.

Reference: https://www.bis.org/publications/201810-guidelines-stress-testing-principles
