# Quantitative Finance Engine — Version 1

**Status:** Implemented domain calculation slice; API and UI integration not included.  
**Scope:** CAPM cost of equity and common-equity/interest-bearing-debt WACC.  
**Implementation:** `apps/api/app/domains/quantitative_finance/cost_of_capital.py`

## 1. Numeric conventions

- Rates are decimal fractions: `0.12` means 12%.
- Inputs and outputs use Python `Decimal`; binary floating-point inputs are rejected.
- Non-finite values are rejected.
- No presentation rounding is performed in the domain layer.
- Rates used together must share the same currency, market-risk basis, and annual period.
- Capital values must share a valuation date and currency basis.

## 2. CAPM

\[
K_e = R_f + \beta (ERP)
\]

Where (R_f) is the risk-free rate, beta is the equity's systematic-risk coefficient, and ERP is the equity risk premium. The function does not estimate beta, choose a risk-free instrument, or infer an ERP. Those remain sourced inputs or explicit analyst assumptions. Negative beta and negative ERP are not silently clamped.

## 3. WACC

\[
WACC = \frac{E}{E+D}K_e + \frac{D}{E+D}K_d(1-T)
\]

Where E and D are market values of common equity and interest-bearing debt, (K_e) is cost of equity, (K_d) is pre-tax cost of debt, and T is the corporate tax rate.

Version 1 excludes preferred equity and other financing classes. It does not silently substitute book values for market values, net cash against debt, estimate tax rates, or infer a debt market value. If a company's capital structure requires additional financing classes, this version is not sufficient without an explicitly reviewed extension.

## 4. Input validation

- Equity and debt market values must be non-negative and not both zero.
- Pre-tax cost of debt must be non-negative.
- Corporate tax rate must be between 0 and 1 inclusive.
- All numeric inputs must be finite Decimals.
- The caller is responsible for ensuring that rates and capital values are comparable in period, currency, and valuation date.

## 5. Traceability requirements for future application services

The pure functions intentionally do not fetch data or persist assumptions. An application service integrating them must record:

- method name and version;
- exact input values and units;
- whether each input is reported, sourced market data, or analyst assumption;
- source/evidence references and observation versions where applicable;
- valuation date, currency, and annualisation basis;
- output precision and presentation rounding policy.

Unapproved observations must not be passed into published research calculations as if they were approved data.

## 6. Explicit exclusions

This release does not implement beta estimation, risk-free-rate selection, ERP estimation, tax shield limitations, preferred shares, lease liabilities, net-debt adjustments, DCF, DDM, bond valuation, or portfolio analytics. These require separate conventions and tests.
