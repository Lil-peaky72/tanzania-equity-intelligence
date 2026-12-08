# Financial metrics calculator

Route: `/financial-metrics`

The calculator accepts paired, analyst-supplied simple periodic returns as percentages. It requires at least three observations, exact equal series lengths and chronological alignment. It does not fetch or fabricate market data.

## Inputs
- Asset or portfolio return series
- Benchmark return series
- Annual effective risk-free rate
- Daily (252), weekly (52) or monthly (12) observation frequency
- Analyst labels for the two series

## Outputs
- Beta, Jensen's alpha (periodic and annualised), CAPM expected return
- Sharpe, Treynor, Sortino and information ratios
- Tracking error, correlation and R-squared
- Annualised arithmetic mean returns and volatility, downside deviation
- CSV export of calculated outputs

## Conventions and limitations
- Beta uses sample covariance divided by sample benchmark variance.
- Annual risk-free rate is converted to an effective periodic rate using `(1 + annualRf)^(1/N) - 1`.
- Jensen alpha and CAPM expected return are annualised by multiplying periodic arithmetic estimates by N.
- Volatility and tracking error use sample standard deviation multiplied by sqrt(N).
- Sharpe uses arithmetic annualised mean excess return divided by annualised standard deviation.
- Sortino downside deviation is calculated relative to the periodic risk-free rate, with zero shortfalls included in the full observation count.
- Treynor is undefined when beta is zero; ratios are shown as unavailable when denominators are zero.
- R-squared is squared Pearson correlation, not a substitute for a full regression with intercept diagnostics.
- Daily/weekly annualisation assumes 252/52 periods. Inputs must be matched by date, currency and return definition. Total-return series are preferred.
- Example data is clearly labelled illustrative and is not historical DSE data.
