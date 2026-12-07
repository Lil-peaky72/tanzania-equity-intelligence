# Portfolio Analytics Engine — Version 1

**Status:** Deterministic calculation domain; no API, persistence, or UI integration.
**Implementation:** `apps/api/app/domains/quantitative_finance/portfolio_*.py`
**Model version:** `1.0.0`

## 1. Scope and interpretation

The engine calculates statistics from caller-supplied return observations,
expected returns, portfolio weights, and covariance matrices. It does not fetch
market data, estimate expected returns, choose a risk-free rate, assign
probabilities, or make investment recommendations. The calculation output is
not itself a market-data observation and does not verify its inputs.

All returns are **simple per-period returns** expressed as decimal fractions
(`0.05` means 5%). The caller must supply returns measured over a consistent
period and currency basis. Price return histories must already reflect the
selected corporate-action and cash-distribution treatment; the engine does not
adjust prices or infer total returns.

Numerical calculations use Python `Decimal` with 50 significant digits and
round-to-nearest, ties-to-even, independent of the caller's Decimal precision
and rounding mode. No presentation rounding is applied. Inputs
must be finite `Decimal` values; binary floats are rejected. The result
dataclasses carry the method version.

## 2. Weighted portfolio and time-series returns

For asset weights \(w_i\) and same-period asset simple returns \(r_i\), the
arithmetic weighted portfolio return is:

\[
R_p = \sum_{i=1}^{N} w_i r_i
\]

Weights must sum to one within an absolute tolerance of \(10^{-40}\). They are
not silently normalized. Negative weights (short positions) are allowed, and
gross leverage is not capped. A single-period return uses the supplied
beginning-of-period weights. The dated-series helper reuses the same weights
at each observation, which represents periodic rebalancing to those target
weights; it does not calculate turnover, intra-period trading, cash flows, or
transaction costs.

For a sequence of period returns, cumulative return compounds wealth:

\[
R_{\mathrm{cum}} = \prod_{t=1}^{T}(1+r_t)-1
\]

The geometric mean per observation is:

\[
\bar r_g = \left(\prod_{t=1}^{T}(1+r_t)\right)^{1/T}-1
\]

When `periods_per_year` \(P\) is explicitly supplied and observations are
assumed equally spaced, annualised compound return is:

\[
R_{\mathrm{ann}} =
\left(\prod_{t=1}^{T}(1+r_t)\right)^{P/T}-1
\]

The engine does not infer a daily, monthly, or annual frequency. A total loss
(`r = -1`) is valid and produces a compounded return of `-1`; a simple return
below `-1` is invalid.

## 3. Date alignment and missing observations

Each return observation has an explicit calendar date and either a finite
simple-return `Decimal` or `None` for missing. Missing values are never
replaced with zero, forward-filled, interpolated, or shifted to another date.
Duplicate asset/date observations are rejected. Dates are exact calendar-date
matches; no trading calendar is assumed.

Portfolio time-series calculations support:

- `REQUIRE_COMPLETE`: every asset must report a value on every date in the
  union of the supplied calendars. An absent observation or explicit missing
  value raises an input error.
- `COMMON_DATES`: use only dates with a non-missing value for every asset.
  Dropped dates are returned as metadata. Weights are not rescaled.

Covariance and correlation support:

- `PAIRWISE`: calculate each matrix cell on that pair's non-missing date
  intersection and report its observation count and aligned dates. Different
  cells can use different samples. Pairwise deletion can produce a non-positive-
  semidefinite (non-PSD) matrix; this is returned unchanged with a false PSD
  flag, and portfolio-risk/optimisation routines reject it.
- `COMMON_DATES`: use the same complete-case date intersection for every pair.

At least two aligned observations are required for every sample covariance or
correlation. Correlation is undefined for a zero-variance asset and raises an
input error rather than returning an arbitrary value.

Results retain the selected alignment, pairwise observation counts, and the
exact aligned dates used for each matrix entry. Explicit matrices carry empty
date lists and zero counts because no sample history was provided.

## 4. Return risk statistics

For \(T \ge 2\) observations, arithmetic mean and **sample** variance are:

\[
\bar r = \frac{1}{T}\sum_{t=1}^{T}r_t,\qquad
s^2 = \frac{1}{T-1}\sum_{t=1}^{T}(r_t-\bar r)^2
\]

Sample standard deviation is \(s=\sqrt{s^2}\). If an explicit number \(P\) of
periods per year is provided, annualised volatility is \(s\sqrt{P}\). This
assumes equally spaced, comparable return intervals and does not adjust for
serial correlation.

For an explicitly supplied per-period downside target \(\tau\), downside
deviation is the root mean square of shortfalls, divided by all observations:

\[
\sigma_d =
\sqrt{\frac{1}{T}\sum_{t=1}^{T}
\min(r_t-\tau,0)^2}
\]

Maximum drawdown is reported as a non-positive simple-return loss. Starting
wealth and its initial peak are both one. At each period \(t\), wealth is
updated by \(W_t=W_{t-1}(1+r_t)\), the peak by
\(H_t=\max(H_{t-1},W_t)\), and drawdown by \(W_t/H_t-1\). The reported value is
the minimum drawdown over the observed path.

## 5. Covariance and correlation

For aligned observations \(x_t,y_t\), sample covariance and Pearson
correlation are:

\[
s_{xy} = \frac{1}{T-1}\sum_{t=1}^{T}(x_t-\bar x)(y_t-\bar y),
\qquad
\rho_{xy} = \frac{s_{xy}}{\sqrt{s_x^2s_y^2}}
\]

Matrix asset order is the supplied return-series order. Observation counts
are reported per matrix entry. A covariance matrix must be square, symmetric,
finite, and have non-negative diagonal entries. The PSD classification uses
exact rational LDL elimination over the finite Decimal entries as represented;
it never clips eigenvalues, rounds matrix entries to force PSD, or repairs an
invalid matrix. Explicit covariance input can be wrapped with
`covariance_matrix_from_values`; its PSD flag is calculated, not trusted from a
caller-supplied flag.

## 6. Portfolio expected return and risk contributions

For expected asset returns \(\mu\), weights \(w\), and covariance matrix
\(\Sigma\), expected portfolio return and variance are:

\[
\mu_p = w^\mathsf{T}\mu,\qquad
\sigma_p^2 = w^\mathsf{T}\Sigma w
\]

Portfolio standard deviation is \(\sigma_p=\sqrt{\sigma_p^2}\). Expected
returns and covariance entries must use the same period and asset order.
Weights are fully invested under the tolerance described above; shorts and
unrestricted leverage remain allowed.

For \(\sigma_p>0\), marginal and component contributions to volatility are:

\[
MRC_i = \frac{(\Sigma w)_i}{\sigma_p},\qquad
CRC_i = w_i MRC_i
\]

Component contributions may be negative for hedging positions, and their sum
reconciles to portfolio standard deviation up to Decimal calculation
precision. For an exactly zero-variance portfolio, component contributions
are zero and marginal contributions are `None` because the volatility
derivative is undefined at zero.

## 7. Markowitz optimisation and efficient frontier

The optimiser solves a transparent equality-constrained quadratic programme:

\[
\min_w\; w^\mathsf{T}\Sigma w
\quad\text{subject to}\quad
\mathbf{1}^\mathsf{T}w=1
\]

For a target expected return \(\mu^*\), it additionally imposes:

\[
\mu^\mathsf{T}w=\mu^*
\]

The implementation forms the corresponding Karush-Kuhn-Tucker linear system
and solves it using deterministic partial-pivot Gauss-Jordan elimination in
Decimal arithmetic. The global minimum-variance portfolio omits the target
return constraint. An efficient frontier is the set of solutions for the
explicit target returns supplied by the caller; no target grid, forecast, or
risk-free rate is invented.

The model is **unconstrained except for full investment**: short selling and
unbounded gross leverage are allowed. There are no long-only, position-limit,
turnover, liquidity, or transaction-cost constraints. It is not a black-box
optimiser and does not clip weights. Covariance matrices must be symmetric and
PSD. Singular KKT systems that do not identify a unique solution are rejected.
All-equal expected returns admit only their common target return.

## 8. Numerical limitations and use requirements

- The Decimal solver uses 50 significant digits but does not estimate
  condition numbers. Ill-conditioned systems may produce unstable weights;
  results should be reviewed before research or publication use.
- Covariance matrices computed with pairwise deletion may fail PSD. Use the
  returned diagnostic and choose a documented common-date sample if a PSD
  covariance matrix is required.
- PSD is assessed for the exact finite Decimal entries passed to the function.
  Finite precision can affect a matrix derived from repeating fractions; the
  engine reports the represented matrix and does not modify it.
- Statistical results do not account for non-synchronous markets, stale
  prices, time-varying weights, transaction costs, taxes, corporate actions,
  or changes in investor cash flows.
- Annualisation is a mathematical transformation of supplied observations,
  not evidence that the underlying market operates at the assumed frequency.

Any production service must preserve input provenance and distinguish
reported observations, market-data observations, and analyst assumptions.
No rates, issuer data, risk-free rates, expected returns, or covariance values
are bundled in this domain.
