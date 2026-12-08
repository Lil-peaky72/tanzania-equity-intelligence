# Equity Liquidity Diagnostics — Version 1

**Status:** Implemented as a pure calculation function and stateless API endpoint; UI integration and market-data ingestion are not included.  
**Implementation:** `apps/api/app/domains/quantitative_finance/equity_liquidity.py`  
**Tests:** `apps/api/tests/test_equity_liquidity.py`

## Purpose

Thinly traded shares can be difficult to value and transact in. Beta corrections alone do not measure liquidity. This module provides transparent diagnostics from observed exchange-session returns, traded values and volumes.

## Inputs and conventions

- Each observation represents one intended exchange session, in chronological order.
- Include explicit zero-trading sessions. Do not omit them and do not forward-fill prices to manufacture returns.
- Returns are simple decimal fractions (0.01 means 1%).
- Traded value is in Tanzanian shillings (TZS); traded volume and shares outstanding use the same share unit.
- All observations must use a consistent currency, session frequency and corporate-action adjustment policy.
- The function does not fetch prices, infer missing sessions, adjust corporate actions, or infer quote data.

## Measures

### Zero-trading-day ratio

`zero_trading_day_ratio = zero_trading_sessions / supplied_sessions`

This is a direct indicator of observed trading inactivity, not a measure of executable market depth.

### Amihud illiquidity

For sessions with positive traded value:

`ILLIQ = mean(|daily simple return| / (daily traded value / 1,000,000))`

The output is average absolute daily price movement per TZS million traded. Higher values indicate greater price movement per unit of traded value. Zero-trading sessions are excluded from this ratio because division by zero is undefined; their frequency is reported separately.

### Average daily turnover

When shares outstanding are supplied:

`average daily turnover = mean(daily traded volume / shares outstanding)`

The mean includes zero-trading sessions. Shares outstanding must be point-in-time appropriate and use the same share unit as traded volume.

### Traded value

The result reports total traded value, average traded value per supplied session (including zero sessions), and median traded value on trading sessions.

## Interpretation and limitations

- These are historical diagnostics, not a forecast of future liquidity or a guarantee that an order can be executed.
- Amihud is sensitive to return frequency, currency, outliers, stale prices and the completeness of trading records. Compare only like-for-like samples.
- A zero-trading-day ratio depends on the supplied session calendar. Missing data must not be mislabeled as a zero-trading session.
- Turnover requires a reliable shares-outstanding figure; the calculation does not infer free float.
- Bid–ask spread, quoted depth, effective spread, market impact curves and days-to-liquidate are intentionally not estimated because this input contract has no quote book, order size, free-float or participation-rate data.
- The module does not alter beta, CAPM, WACC, portfolio risk or valuation assumptions and does not select a production liquidity premium.

## References

- Amihud, Y. (2002). Illiquidity and stock returns: Cross-section and time-series effects. *Journal of Financial Markets*, 5(1), 31–56. https://doi.org/10.1016/S1386-4181(01)00024-6
- Amihud's measure is used here as a transparent historical proxy; this implementation does not claim to reproduce every empirical specification or data treatment in the paper.
