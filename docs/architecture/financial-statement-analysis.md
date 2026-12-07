# Financial statement analysis engine

## Scope

This backend domain provides deterministic common-size and horizontal analysis
from explicitly supplied issuer statement line items. It does not retrieve
financial statements, map provider labels, infer missing values, or generate
investment recommendations.

## Common-size methodology

- Income statement: each line item divided by reported revenue.
- Balance sheet: each line item divided by reported total assets.
- Cash flow statement: each line item divided by reported revenue.

Outputs are decimal fractions: 0.25 represents 25%. Negative reported values
remain negative. A missing or zero denominator produces an unavailable
(null) proportion, never a fabricated zero.

## Horizontal analysis

For comparable line items:

- Absolute change = current value - prior value.
- Percentage change = absolute change / absolute value of prior value.

Percentage change is unavailable if either observation is missing or the
prior value is zero. Comparisons require the same currency and reporting
duration. Annual and interim periods must not be compared as if equivalent.

## Accounting equation

When total assets, total liabilities and total equity are all supplied:

Assets - (Liabilities + Equity) = difference

The result reports whether the equation balances exactly at the supplied
precision. It does not silently apply a tolerance or adjust reported figures.

## Data and interpretation limitations

- The caller must supply canonical line-item names and reported values.
- Source reference is retained with each analysis result.
- No official DSE issuer data is bundled.
- This is analytical arithmetic, not an IFRS compliance opinion or audit.
- Comparisons across restated, differently classified or differently
  consolidated statements require analyst review before interpretation.
- Ratios and growth rates do not establish causation or investment merit.

## Open-source research

The implementation was informed by public design patterns in FinanceToolkit
(transparent, formula-oriented financial metrics) and open financial
statement-analysis projects (canonical statement inputs, common-size and
horizontal analysis, and offline deterministic tests). No third-party
implementation code is copied into TEI. Verify the upstream licence and
version before any future code reuse.
