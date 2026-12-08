# Cost of capital laboratory

Route: `/cost-of-capital`

## Inputs
Risk-free rate, levered beta, equity risk premium, country risk premium, pre-tax cost of debt, tax rate, current market-value debt/equity weights, optional unlevered beta, and target capital structure weights.

## Outputs
CAPM cost of equity, country-adjusted cost of equity, after-tax cost of debt, WACC, derived unlevered beta, target relevered beta and equity risk premium contribution. Results can be exported to CSV.

## Formulas
- CAPM: `Ke = Rf + βL × ERP`
- Country-adjusted cost of equity: `Ke = Rf + βL × ERP + CRP`
- After-tax cost of debt: `Kd(1 − T)`
- WACC: `E/V × Ke + D/V × Kd(1 − T)`
- Simplified unlevering: `βU = βL / [1 + (1 − T) × D/E]`
- Simplified relevering: `βL,target = βU × [1 + (1 − T) × Dtarget/Etarget]`

## Limitations
- Simplified Hamada beta assumes zero debt beta. Debt beta is captured as a reference input but is not used in the simplified calculation.
- Cost of equity includes CRP as a separate additive premium. Avoid double counting if ERP already embeds country risk.
- WACC requires market-value capital weights summing to 100%, consistent currency and valuation date.
- Currency is context only; the tool does not convert nominal rates across currencies.
- No market data is fetched, inferred or fabricated. Assumptions must be sourced by the analyst.
- This calculator is a transparent assumption model, not a substitute for a full valuation policy or independent review.
