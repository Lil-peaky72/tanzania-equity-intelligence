# Earnings-quality indicators v1

## Purpose

This module calculates transparent relationships between reported net income,
operating cash flow, average total assets, revenue and selected working-capital
balances. It is intended to help analysts identify areas for further review.
It does not score fraud risk, detect manipulation, provide an audit opinion or
make investment recommendations.

## Period indicators

All amounts must be reported in one currency and refer to the same reporting
period.

- **Accruals** = net income - cash flow from operating activities.
- **Average total assets** = (opening total assets + closing total assets) / 2.
- **Accrual ratio** = accruals / average total assets.
- **Operating cash flow to net income** = operating cash flow / net income.
- **Operating cash flow margin** = operating cash flow / revenue.

Ratios with zero denominators are unavailable, not zero. Signed values are
preserved, including negative earnings and negative operating cash flow.

## Period comparison

For comparable periods:

- **Growth** = (current value - prior value) / absolute prior value.
- **Receivables growth divergence** = receivables growth - revenue growth.
- **Inventory growth divergence** = inventory growth - revenue growth.

A positive divergence means the relevant working-capital balance grew faster
than revenue. It can reflect legitimate business changes, seasonality,
acquisitions, pricing, credit terms, stock-building or classification changes.
It is a review prompt, not evidence of misstatement. Growth is unavailable
when either input is missing or the prior value is zero.

Comparisons require the same currency and reporting duration. The caller must
review restatements, changes in consolidation scope, accounting policies and
line-item definitions before interpreting the result.

## Data integrity and limitations

- Inputs are explicitly reported values; no missing data is inferred.
- Each period retains its source reference.
- All financial inputs use finite Decimal values.
- The model does not adjust for seasonality, acquisitions, inflation, FX,
  non-cash exceptional items or industry-specific working-capital cycles.
- The ratios should be interpreted together with notes to the accounts,
  accounting policies, cash-flow classifications and business context.
- No Tanzanian issuer values or market data are embedded in this module.

## Open-source design research

The approach follows transparent, formula-first financial analysis patterns
seen in FinanceToolkit and public financial-statement analysis projects:
explicit inputs, reproducible calculations, clear missing-value semantics
and offline tests. No third-party implementation code is copied.
