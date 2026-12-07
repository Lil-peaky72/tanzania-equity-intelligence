# Financial Calculation Standards

**Status:** Initial engineering standard  
**Purpose:** Prevent formula ambiguity, hidden assumptions, and irreproducible outputs.

## 1. General rules

1. Every calculation defines its formula, inputs, units, timing convention, and edge cases.
2. Distinguish reported facts, user assumptions, market conventions, and model estimates.
3. Use decimal-safe representations for monetary values where appropriate; do not rely on binary floating point for persisted currency amounts.
4. Preserve precision internally and apply rounding only at documented presentation boundaries.
5. Reject invalid inputs explicitly; do not silently coerce missing values to zero.
6. Return calculation metadata: method/version, input references, assumptions, warnings, and output units.
7. Test normal cases, boundary cases, invalid inputs, and independently calculated benchmark examples.

## 2. Equity valuation

Planned calculation families:
- DCF: forecast cash flows, discount factors, terminal value, enterprise-to-equity bridge, and per-share value
- DDM: dividend timing, growth assumptions, cost of equity, and model validity conditions
- CAPM: risk-free rate, beta, equity risk premium, and currency/market consistency
- WACC: market-value capital weights, cost of debt, tax assumptions, and cost of equity
- Multiples: clearly defined numerator, denominator, period, and peer selection

The engine must warn when assumptions violate model conditions (for example, a Gordon growth rate at or above the required return).

## 3. Fixed income

Before implementation, explicitly select and document:
- day-count conventions (Actual/Actual, Actual/365, Actual/360, 30/360 as relevant)
- business-day calendars and date-adjustment rules
- coupon frequency and compounding convention
- settlement date and ex-coupon handling
- clean price, accrued interest, and dirty price relationship
- yield convention and numerical solver tolerances

Never assume a universal 360- or 365-day basis. The instrument terms and applicable market convention determine the basis.

## 4. Portfolio and risk

Specify return type (simple or logarithmic), frequency, currency, missing-observation treatment, corporate-action treatment, and annualisation convention. Covariance and correlation calculations must use aligned observations and disclose sample size and estimator.

## 5. Academic statistics

Record dataset version, variable definitions, units, transformations, missing-data treatment, model specification, assumptions, standard errors, and software/calculation version. Results should be reproducible from the exported dataset and method description.

## 6. Testing

- Golden tests: published or independently verified worked examples.
- Property tests: mathematical invariants and monotonicity where valid.
- Regression tests: protect previously verified outputs.
- Cross-checks: compare selected results with an independent implementation or trusted reference.
- No model output is accepted solely because it looks plausible.
