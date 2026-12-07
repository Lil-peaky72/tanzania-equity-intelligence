# Portfolio Return and Risk Analytics — Methodology v1

**Status:** Initial deterministic domain implementation  
**Model version:** 1.0.0  
**Scope:** Periodic simple-return statistics, sample covariance/correlation, portfolio variance and Euler risk attribution.

## 1. Input conventions and boundaries

All returns and weights are supplied as finite Python `Decimal` values. Returns are simple periodic returns expressed as decimal fractions (for example, `0.025` means 2.5%). Each asset return series must already be aligned to the same ordered observation dates and use a consistent currency and return basis.

This version does not retrieve market data, align calendars, adjust prices for dividends/splits, convert currencies, infer missing values, or establish whether a supplied return series is investable. Missing observations must be resolved upstream under a documented policy. Unequal series lengths are rejected.

## 2. Single-series statistics

For observations (r_1,\ldots,r_n), the arithmetic mean is:

\[
\bar r=\frac{1}{n}\sum_{t=1}^{n}r_t
\]

Sample variance and sample standard deviation use (n-1) degrees of freedom:

\[
s^2=\frac{1}{n-1}\sum_{t=1}^{n}(r_t-\bar r)^2,
\qquad s=\sqrt{s^2}
\]

Downside deviation is measured relative to an explicit target return (T). This implementation divides by all (n) observations:

\[
DD_T=\sqrt{\frac{1}{n}\sum_{t=1}^{n}\min(r_t-T,0)^2}
\]

Maximum drawdown compounds simple returns from initial wealth (W_0=1). For each period, (W_t=W_{t-1}(1+r_t)), running peak (P_t=\max_{0\leq j\leq t}W_j), and drawdown (D_t=1-W_t/P_t). Maximum drawdown is the maximum observed (D_t).

## 3. Covariance and correlation

For aligned asset returns (r_{i,t}), the sample covariance is:

\[
\operatorname{Cov}(i,j)=\frac{1}{n-1}\sum_{t=1}^{n}(r_{i,t}-\bar r_i)(r_{j,t}-\bar r_j)
\]

Pearson correlation is covariance divided by the product of sample standard deviations. Correlation is undefined when either asset has zero sample variance; the corresponding matrix cell is represented as null rather than a fabricated zero. Covariance remains available.

All series must contain the same number of observations. Pairwise deletion and automatic date alignment are not implemented because they can produce inconsistent samples and non-positive-semidefinite covariance matrices.

## 4. Portfolio expected return and risk

For weights (w_i), with (sum_i w_i=1), portfolio arithmetic expected periodic return is:

\[
E[R_p]=\sum_i w_i\bar r_i
\]

For sample covariance matrix (\Sigma):

\[
\sigma_p^2=w^T\Sigma w,
\qquad \sigma_p=\sqrt{w^T\Sigma w}
\]

Weights are long-only by default. Negative weights require explicit `allow_short_selling=True`. This switch does not model margin, borrow availability, financing costs, leverage limits or short-sale constraints.

## 5. Risk attribution

Let (m=\Sigma w). Marginal contribution to portfolio standard deviation is:

\[
MRC_i=\frac{(\Sigma w)_i}{\sigma_p}
\]

Component contribution is:

\[
CRC_i=w_i\,MRC_i
\]

Percentage contribution is (CRC_i/\sigma_p). Euler contributions reconcile to total portfolio volatility when portfolio variance is positive. Individual contributions can be negative, for example when an asset hedges the rest of the portfolio.

## 6. Annualisation

For an explicitly supplied number of periods per year (k):

\[
\mu_{annual,arith}=k\bar r,
\qquad \sigma_{annual}=\sqrt{k}\,s
\]

The annualised return is an arithmetic scaling, not a compounded/geometric annual return. The engine does not infer whether (k) should be 12, 52, 252 or another value; that depends on the supplied observation frequency and market calendar.

## 7. Limitations and next stages

This first slice does not implement geometric annual return, time-weighted or money-weighted returns, benchmark-relative measures, risk-free-adjusted ratios, efficient-frontier optimisation, transaction costs, rebalancing, or historical market-data ingestion. It does not independently establish covariance-matrix positive semidefiniteness for every possible portfolio; invalid/non-positive portfolio variance is rejected at the portfolio-risk boundary.

No market data, risk-free rate, expected-return forecast, or investment recommendation is inferred. The result is only as reliable as the explicit input series, date alignment, currency basis and upstream adjustments.
