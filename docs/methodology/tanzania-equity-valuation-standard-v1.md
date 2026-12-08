# Tanzania Equity Valuation Standard v1

**Status:** Proposed analytical standard; model-specific assumptions require analyst approval.

## 1. Core principles

1. A valuation is an estimate conditional on assumptions, not an observed market fact.
2. Every material input needs a source, date, unit, currency, and status: reported, calculated, analyst assumption, or scenario.
3. Use approved and versioned issuer observations. Never silently fill missing statements or market data.
4. Keep reported historical figures separate from analyst normalisations and forecasts.
5. Present ranges and sensitivities where uncertainty is material; avoid false precision.
6. Store calculation methodology and model version with every result.

## 2. Currency and nominal/real consistency

- Forecast cash flows, discount rates, terminal value, and enterprise/equity bridge must use a consistent currency and nominal/real basis.
- Nominal TZS cash flows must be discounted using a nominal TZS discount rate. Do not combine nominal TZS cash flows with a USD or real discount rate.
- If translating a foreign-currency model, document the FX path and date convention. Do not mix spot FX, average FX, and closing FX without an explicit reason.
- State whether figures are TZS, TZS thousands, or TZS millions at every model boundary.
- Historical inflation and FX movements may inform forecasts but must not be unexplained plug factors.

## 3. CAPM and cost of equity

Base specification:

Cost of equity = Risk-free rate + beta × equity risk premium

Each input needs independent evidence and a date:

- **Risk-free rate:** identify government security or curve point, tenor, observation date, currency, and yield convention. Select a maturity defensible relative to forecast horizon; explain any proxy.
- **Beta:** identify security, benchmark, return frequency, lookback window, price-adjustment method, estimation date, and regression diagnostics. Report raw and adjusted beta separately. Include observations, R-squared, standard error, and thin-trading treatment when available.
- **Equity risk premium:** record whether historical, implied, survey-based, or analyst-estimated; specify geography, currency, date, and whether country risk is already included.

Tanzania-market cautions:

- Thin trading, infrequent transactions, stale prices, short histories, and small samples can make local beta unstable or misleading.
- A low regression beta is not proof of low risk when trading is sparse.
- If using regional, global, or bottom-up beta, explain peer set, unlevering/relevering assumptions, capital structure, and country/currency adjustments.
- Do not add a separate country-risk premium if the selected ERP already includes the same country risk.
- If a proxy is used because a reliable local input is unavailable, label it as a proxy and show a sensitivity range.

## 4. Cost of debt and WACC

For a conventional enterprise DCF:

WACC = (E / (E + D)) × Re + (D / (E + D)) × Rd × (1 − T)

E and D are market-value equity and debt weights where observable/defensible; Re is cost of equity; Rd is pre-tax cost of debt; T is the applicable marginal tax assumption.

Document debt instruments included, balances, currency, maturity, interest rate, lease treatment, whether debt cost is current marginal borrowing cost or historical effective interest, tax-rate source and effective date, tax-loss or tax-shield limitations, capital-structure date, and treatment of cash, minority interests, leases, pensions, and other claims.

Do not use book equity as market equity without justifying the proxy. Do not apply an interest tax shield mechanically when the company cannot use the deduction or the model's tax treatment says otherwise. Match discount-rate currency to cash-flow currency.

## 5. DCF model selection

Choose the model based on the cash flows being valued:

- **FCFF:** discount unlevered free cash flow at WACC to estimate enterprise value; then bridge to equity value by deducting debt and other senior claims and adding non-operating cash/assets, avoiding double counting.
- **FCFE:** discount cash flow available to equity holders at cost of equity; do not subtract debt again after deriving equity value.
- **Dividend discount model:** use when dividends meaningfully and sustainably represent distributable equity cash flows; document payout and growth assumptions.

A common FCFF operating build is:

FCFF = EBIT × (1 − tax rate) + D&A − capital expenditure − change in net working capital

Define working-capital sign convention and treatment of exceptional items. Reconcile forecast operating profit, taxes, reinvestment, and cash flow. Do not infer capex or working capital from an unexplained balancing figure.

## 6. Forecast design

- Start from approved historical statements and explain all normalisations.
- Separate volume, price/mix, margins, operating costs, working capital, capex, financing, and tax drivers where material.
- Use explicit forecast periods and a stated fiscal-year convention.
- Identify one-off items; do not annualise unusual periods without justification.
- Link forecast growth to operating capacity, market structure, inflation, FX exposure, regulation, competition, and issuer-specific evidence.
- Distinguish management guidance, consensus, analyst estimates, and scenario assumptions.
- Base, upside, and downside cases must change named drivers rather than apply arbitrary percentages to final value.

## 7. Terminal value

Perpetual-growth method:

Terminal value = Final forecast-year cash flow × (1 + g) / (WACC − g)

WACC must exceed perpetual growth g. Growth must match currency and nominal/real basis. Explain why terminal growth is sustainable beyond the explicit forecast period. Check terminal reinvestment and return on invested capital for economic coherence. Report terminal value as a share of enterprise/equity value; a high share signals elevated sensitivity.

An exit-multiple terminal value requires a defined metric, comparable-company rationale, valuation date, and sensitivity. Do not present it as independent evidence if the multiple is reverse-engineered from the same DCF.

## 8. Multiples and peer analysis

For each peer and subject company, align reporting period and fiscal-year basis; accounting definitions and consolidation scope; currency and unit scale; market-price date and share count; net debt, leases, minority interests, and exceptional items; and growth, margins, risk, and liquidity context.

Use forward multiples only when forecast definitions and periods are comparable. Exclude or explain loss-making, distressed, stale-price, or structurally dissimilar peers. Report median and range, not only mean. A small or weak peer set is a limitation, not a reason to manufacture comparables.

## 9. Liquidity, size, and control considerations

Thin trading and limited free float may affect reliability of observed prices, beta, and peer multiples. Describe liquidity using observable measures such as trading frequency, turnover, bid-ask spread where available, free float, and days without trades.

Do not apply a generic Tanzania discount, small-cap discount, or liquidity haircut without evidence and a documented method. If a liquidity or control adjustment is used, state whether it is embedded in cash flows, discount rate, or a separate adjustment; avoid double counting. Distinguish minority value from control value.

## 10. Sensitivity and scenario requirements

At minimum, show sensitivity to assumptions that materially drive value, typically cost of equity/WACC; terminal growth or exit multiple; revenue/volume growth; operating margin; FX or commodity exposure where material; and reinvestment/capex assumptions where material.

Show a two-way WACC-versus-growth table for a perpetual-growth DCF. Include downside and upside scenarios with named driver changes. Every sensitivity cell must be recalculated by the same model engine, not manually typed.

## 11. Share value and per-share bridge

Document diluted or basic share count selected and why; treasury shares, options, convertibles, and other dilution; equity-value date and share-count date; treatment of non-controlling interests and preference claims; and whether the result is per ordinary share and the relevant share class.

Do not divide enterprise value directly by shares. Do not subtract net debt twice. Ensure currency and scale of equity value match share count and quoted share price.

## 12. Required valuation output

Every published valuation should include:

1. Valuation date and subject security.
2. Selected method(s) and rationale.
3. Source list and approved observation versions.
4. Historical financial summary and normalisations.
5. Forecast drivers and explicit assumptions.
6. Risk-free rate, beta, ERP, cost of equity, cost of debt, tax, capital weights, and WACC where applicable.
7. Enterprise-to-equity bridge.
8. Share-count and per-share calculation.
9. Base/upside/downside values and sensitivities.
10. Key risks, data limitations, and confidence level.
11. Methodology version, model version, reviewer, and preparation timestamp.

## 13. Model validation checklist

- [ ] Cash flows and discount rate use the same currency and nominal/real basis.
- [ ] Forecasts reconcile to approved historical source observations.
- [ ] Units and scale are consistent throughout.
- [ ] CAPM inputs are dated and independently sourced.
- [ ] Beta diagnostics and thin-trading limitations are disclosed.
- [ ] ERP and country-risk components are not double counted.
- [ ] WACC weights and debt/tax treatment are documented.
- [ ] Terminal growth is below WACC and economically justified.
- [ ] Enterprise-to-equity bridge is complete and non-duplicative.
- [ ] Share count and dilution are supported.
- [ ] Sensitivities are generated by the calculation engine.
- [ ] Output is reproducible from versioned inputs and assumptions.

## 14. Limitations and governance

This is a model-governance baseline, not investment advice and not a claim that any particular DSE security has been valued. Tax, accounting, market-data, and listing requirements must be checked against authoritative materials current at the valuation date. Analyst assumptions must never be relabelled as official market data.
