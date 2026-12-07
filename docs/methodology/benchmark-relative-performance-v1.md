# Benchmark-Relative and Risk-Adjusted Performance — Methodology v1

**Model version:** 1.0.0

## Inputs and boundaries

Inputs are finite Decimal periodic simple returns for an asset and a benchmark, already aligned by date and expressed in the same currency and total-return basis. The risk-free rate is an explicitly supplied constant per-period rate. The annualisation frequency is an explicit positive integer. The engine does not fetch prices, align calendars, infer a risk-free series, adjust corporate actions, or fill missing observations.

## Beta and Jensen alpha

Sample beta is sample covariance of asset and benchmark returns divided by benchmark sample variance. Jensen alpha per period is the mean asset excess return less beta times mean benchmark excess return:

`beta = Cov(asset, benchmark) / Var(benchmark)`

`alpha = mean(asset - rf) - beta * mean(benchmark - rf)`

Benchmark variance must be positive to estimate beta. A zero denominator for an individual ratio (zero asset volatility, zero downside deviation, zero beta, or zero tracking error) yields null for that ratio while preserving other defined outputs.

## Risk-adjusted ratios

Sharpe ratio is annualized as mean periodic asset excess return divided by sample standard deviation of asset periodic returns, multiplied by square root of periods per year.

Sortino ratio uses the root-mean-square downside shortfall of asset excess returns relative to zero. All observations are in its denominator; the target is not inferred.

Treynor ratio is annualized arithmetic excess return divided by beta. Negative beta is retained as supplied by the sample estimate; zero beta makes the ratio undefined.

## Benchmark-relative measures

Tracking error is sample standard deviation of periodic active returns (asset less benchmark), annualized by square root of periods per year.

Information ratio is mean periodic active return divided by periodic tracking error, multiplied by square root of periods per year.

## Interpretation and limitations

Annualization assumes a consistent observation frequency and does not imply independent or identically distributed returns. Arithmetic annualization is used for ratios; no geometric compounding is implied. The constant risk-free-rate assumption is a simplifying explicit input, not a claim that the risk-free rate was constant historically. The engine does not provide statistical significance, confidence intervals, factor attribution, downside beta, rolling estimates, or investment recommendations.
