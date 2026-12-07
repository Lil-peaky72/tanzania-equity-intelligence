# Equity Trading Comparables Methodology v1

**Implementation:** deterministic Decimal calculations  
**Scope:** trading multiples, peer median summaries and equity-multiple implied share prices  
**Method version:** 1.0.0

## Trading multiples

Market capitalisation is share price multiplied by diluted shares. Enterprise value is market capitalisation plus net debt, where net debt is interest-bearing debt less cash; negative net debt represents net cash.

- P/E = market capitalisation / net income
- P/B = market capitalisation / book equity
- P/S = market capitalisation / revenue
- EV/EBITDA = enterprise value / EBITDA
- EV/Sales = enterprise value / revenue

A multiple is undefined (null) when its denominator is zero or negative. Enterprise-value multiples are also undefined when enterprise value is non-positive. The engine does not transform negative earnings or EBITDA into positive multiples.

## Peer benchmark

The peer summary reports the median, minimum, maximum and observation count of supplied positive multiples. Null observations are excluded. The engine does not select peers, retrieve data, apply peer weights, winsorise outliers or decide whether companies are economically comparable. Analysts must document peer selection, fiscal period, accounting basis, currency and valuation date.

## Implied equity value

For an equity multiple such as P/E or P/B:

Implied equity value = selected multiple × target equity financial metric

Implied share price = implied equity value / diluted shares

This function is not for EV/EBITDA or EV/Sales. Enterprise-value multiples require an enterprise value calculation and a separately documented bridge subtracting net debt and other senior claims and adding non-operating assets before dividing by diluted shares.

## Limitations

- All monetary inputs must use a consistent currency, reporting period and valuation date.
- Diluted shares must use a consistent post-corporate-action basis.
- The engine performs no data retrieval, accounting normalisation, peer selection or forecasting.
- A peer median is descriptive, not proof that the peer group is appropriate.
- Multiples can be misleading when business models, leverage, growth, profitability or accounting policies differ.
- Results are calculation outputs, not investment recommendations.
