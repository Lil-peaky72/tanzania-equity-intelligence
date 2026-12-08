# Thin-Trading Beta Estimation — Version 1

**Status:** Implemented as a pure calculation function; API and UI integration are not included.  
**Implementation:** `apps/api/app/domains/quantitative_finance/beta_estimation.py`  
**Tests:** `apps/api/tests/test_beta_estimation.py`

## Purpose

A share that does not trade in every observation period can exhibit stale or asynchronous prices. A conventional OLS regression may then understate or otherwise distort measured systematic risk. This module reports three estimates side by side so the analyst can inspect the sensitivity rather than silently substituting one number.

## Inputs and conventions

- Asset and market inputs are simple periodic returns represented as `Decimal` fractions.
- The two series must already be aligned to the same ordered dates and observation frequency.
- At least six paired observations are required by the implementation; this is a computational floor, not a claim that six observations are statistically adequate.
- No prices are fetched, dates aligned, missing observations filled, corporate actions adjusted, or benchmark selected by the function.
- Return series should use a consistent currency, frequency, and return convention. Prefer consistently adjusted total-return series where reliable data are available.
- Do not forward-fill stale prices and then treat the resulting zero returns as genuine trading observations without an explicit, documented policy.

## Estimates

### Conventional OLS

`beta_OLS = Cov(R_i, R_m) / Var(R_m)`

This uses all aligned observations and is reported as the baseline estimate.

### Scholes–Williams

`beta_SW = (beta_lag + beta_OLS + beta_lead) / (1 + 2*rho_m)`

The lag and lead slopes use adjacent market-return observations. `rho_m` is the first-order market-return autocorrelation. A zero adjustment denominator is rejected rather than producing an undefined result.

### Dimson

A multiple regression is estimated on the interior observations:

`R_i,t = alpha + b_lag*R_m,t-1 + b_0*R_m,t + b_lead*R_m,t+1 + error_t`

The reported Dimson beta is `b_lag + b_0 + b_lead`. Singular lead/lag regressions are rejected.

## Interpretation and safeguards

- The three estimates are diagnostics, not interchangeable truths. Report the method, observation count, sample period, return frequency, benchmark, and data source with any published beta.
- Do not automatically choose the largest, smallest, or adjusted estimate. Explain the selected estimate and show sensitivity where estimates differ materially.
- Scholes–Williams and Dimson corrections do not cure poor source quality, non-synchronous corporate-action treatment, survivorship bias, benchmark mismatch, or very short samples.
- For thinly traded DSE shares, consider comparing daily, weekly, and monthly estimates when reliable observations permit. State the frequency; do not manufacture observations to make samples comparable.
- A beta estimate is not a standalone measure of liquidity, total risk, or expected return. CAPM inputs and valuation assumptions remain separate, explicit decisions.
- The current result exposes OLS R-squared and first-order market autocorrelation as diagnostics. It does not calculate confidence intervals or statistical significance; those should not be implied.

## Scope boundary

This release adds a deterministic calculation primitive and regression tests. It does not connect the estimator to live DSE data, alter existing CAPM/WACC defaults, change API contracts, or select a production beta for any issuer.
