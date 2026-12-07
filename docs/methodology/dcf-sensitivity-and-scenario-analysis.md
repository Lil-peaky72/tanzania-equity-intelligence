# DCF Sensitivity and Scenario Analysis — Methodology v1

**Status:** Deterministic domain implementation; no API, UI, data retrieval, or persistence integration.  
**Method version:** `1.0.0`

## 1. Purpose

This module makes the effect of explicitly supplied DCF assumptions inspectable. It complements the enterprise DCF engine; it does not replace it or generate forecasts.

All monetary inputs must share one currency and valuation-date basis. Rates are annual decimal fractions. Values remain unrounded `Decimal` outputs until a presentation layer applies a documented rounding policy.

## 2. Two-dimensional sensitivity

The sensitivity function evaluates every combination of:

- WACC values supplied by the caller; and
- terminal growth rates supplied by the caller.

Each cell is the DCF intrinsic value per diluted share calculated using the existing DCF engine. The result preserves the caller's axis order. Rows correspond to terminal growth rates; columns correspond positionally to WACC values.

No interpolation, extrapolation, smoothing, or default axis values are applied. Empty axes, non-finite values, and duplicate axis values are rejected. If any WACC-growth combination violates DCF model constraints (including WACC greater than terminal growth), the calculation fails explicitly; invalid cells are never silently replaced with zero or omitted.

## 3. Scenario analysis

A scenario is a complete, named DCF input set. Each scenario explicitly supplies forecast FCFF, WACC, terminal growth, net debt, diluted shares, and optional other claims and non-operating assets.

Scenarios are evaluated in caller-supplied order. Names must be non-empty and unique after trimming and case normalization. The result retains the full underlying DCF result for audit and downstream presentation.

The engine does not assign probabilities, calculate expected values, label a scenario as objectively likely, or infer bear/base/bull assumptions. Those labels and inputs are analyst-supplied. A probability-weighted valuation, if required, must be a separately specified method with explicit probability validation and disclosure.

## 4. Validation and failure behavior

- Each sensitivity cell uses the existing DCF input validation.
- Each scenario uses the existing DCF input validation.
- Invalid assumptions raise `CalculationInputError`; no silent correction occurs.
- The analysis layer does not modify the DCF model, its terminal value convention, or its equity bridge.
- Results preserve full Decimal precision; presentation rounding is outside this module.

## 5. Limitations

Version 1 supports enterprise FCFF DCF sensitivity and explicit DCF scenarios only. It does not provide DDM sensitivity, Monte Carlo simulation, probabilistic distributions, reverse DCF, tornado charts, forecast generation, data ingestion, or investment recommendations. Those capabilities require separate methodology and test coverage.

## 6. Lineage requirements for future integration

Any application service that stores or publishes these outputs should preserve:

- model and analysis method versions;
- valuation date and currency;
- all base and scenario assumptions, including axis values and ordering;
- source observation IDs and versions for reported inputs;
- analyst identity and rationale for assumptions;
- unrounded results and the presentation rounding policy.

Unapproved observations must not be represented as approved financial facts.
