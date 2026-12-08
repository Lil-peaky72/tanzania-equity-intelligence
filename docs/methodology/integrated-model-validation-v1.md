# Integrated Portfolio and Fixed-Income Model Validation

Version: 1.0  
Ruleset: `financial-model-validation-v1`

## Purpose

TEI's unified validation reports now cover the outputs of the portfolio-risk and
fixed-income calculation engines in addition to the existing CAPM, WACC,
financial-statement, benchmark-performance and DCF checks. Validation is
read-only: it does not repair inputs, alter calculated outputs, or imply that
market data or source documents have been independently verified.

## Portfolio risk

`validate_portfolio_risk_result` checks:

- asset, weight and component-contribution dimensions;
- fully-invested weights summing to 1;
- non-negative variance and volatility, and volatility = square root of variance;
- Euler component risk contributions summing to portfolio volatility when volatility is positive;
- covariance matrix dimensions, symmetry and non-negative diagonal variances.

A zero-volatility portfolio receives a warning because marginal risk attribution
is undefined or uninformative in that case. This structural review is not a
substitute for positive-semidefinite and observation-alignment checks performed
by the covariance calculation engine.

## Fixed income

The adapters cover:

- **Bond pricing:** each discounted cash flow is recomputed from its amount,
  annual-effective yield and supplied year fraction; the dirty price is
  reconciled to the sum of discounted cash flows.
- **Yield to maturity:** the reported price residual is reconciled to
  repriced price less target dirty price, and checked against a caller-supplied
  tolerance.
- **Duration and convexity:** domain/sign checks and the modified-duration
  identity, Macaulay duration / (1 + annual-effective yield).
- **Credit spread risk:** base yield decomposition, CS01/spread-duration
  arithmetic, and scenario yield and price-change reconciliation.

All rates are decimal fractions. One basis point is 0.0001. The fixed-income
checks do not estimate default probability, recovery, issuer ratings or yield
curves. They validate the supplied deterministic calculation result only.

## Use

Import the adapters from
`app.domains.quantitative_finance.model_validation_integrations`, or use the
package-level exports:

- `validate_portfolio_risk_result`
- `validate_bond_price_result`
- `validate_ytm_result`
- `validate_bond_risk_measures_result`
- `validate_credit_spread_risk_result`

## API and user interface

The calculation response envelope includes an optional `validation_report`
for supported calculations. The current API integration attaches reports to
CAPM, WACC, DCF (including reproducible DCF), portfolio risk, bond pricing,
YTM, bond risk measures, credit-spread risk and benchmark performance.

The DCF and fixed-income workspaces render the returned report. The portfolio
risk workspace includes a live risk calculator that submits aligned asset
return series and weights to the portfolio-risk API, then displays its returned
validation report. Existing calculator outputs are not modified by validation.

Reports use the shared `passed`, `warning` and `failed` statuses, stable
issue codes, severities and affected-input labels. A warning means analyst
review is appropriate; a failed report indicates a mathematical or structural
reconciliation did not pass. It does not automatically block or change a
calculation.
