# DCF and DDM Sensitivity and Scenario Analysis — Methodology v1

**Status:** Deterministic domain implementation; no API, UI, data retrieval, or persistence integration.  
**Method version:** `1.0.0`

## 1. Purpose and conventions

This module evaluates explicitly supplied valuation assumptions using the existing DCF and DDM engines. It does not forecast cash flows or dividends, retrieve market data, assign scenario probabilities, or recommend investments.

Monetary inputs must share one currency and valuation-date basis. Rates are annual decimal fractions. Values remain unrounded `Decimal` outputs until a presentation layer applies a documented rounding policy.

## 2. Sensitivity analysis

The DCF function evaluates every supplied WACC and terminal-growth pair. The DDM functions evaluate every supplied cost-of-equity and growth pair for either Gordon-growth or multi-stage DDM.

Rows correspond to growth rates; columns correspond positionally to discount-rate values. Caller-supplied axis order is preserved. No interpolation, extrapolation, smoothing, or default axis values are applied.

Empty axes, non-finite values, and duplicate axis values are rejected. Each cell uses the underlying valuation engine. If any pair violates model constraints (for example, discount rate must exceed terminal growth), the full calculation fails explicitly; invalid cells are never replaced with zero or silently omitted.

## 3. Scenario analysis

DCF scenarios contain explicit forecast FCFF, WACC, terminal growth, net debt, diluted shares, and optional other claims and non-operating assets.

DDM scenarios may use either:
- Gordon growth: next-year dividend per share, cost of equity, and perpetual growth; or
- Multi-stage DDM: explicit annual dividends, cost of equity, and terminal growth.

Scenarios are evaluated in caller-supplied order. Names must be non-empty and unique after trimming and case normalization. Results retain the full underlying valuation result.

The engine does not assign probabilities, calculate expected values, or infer bear/base/bull assumptions. Scenario labels and all inputs are analyst-supplied. Probability-weighted valuation requires a separately specified method with explicit probability validation and disclosure.

## 4. Validation and failure behavior

- Each sensitivity cell and scenario uses the existing DCF or DDM input validation.
- Invalid assumptions raise `CalculationInputError`; no silent correction occurs.
- The analysis layer does not modify the underlying valuation formulas or conventions.
- Results preserve full Decimal precision; presentation rounding is outside this module.

## 5. Limitations

Version 1 supports enterprise FCFF DCF and Gordon/multi-stage DDM sensitivity and named scenarios only. It does not provide Monte Carlo simulation, probabilistic distributions, reverse DCF, tornado charts, forecast generation, data ingestion, or investment recommendations.

## 6. Lineage requirements for future integration

Any application service that stores or publishes these outputs should preserve model and analysis versions, valuation date and currency, all assumptions and axis ordering, source observation IDs and versions, analyst identity and rationale, unrounded results, and presentation rounding policy.

Unapproved observations must not be represented as approved financial facts.
