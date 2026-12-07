# FX Translation Foundation v1

## Quote convention

An FX quote stores a rate as units of `quote_currency` for one unit of
`base_currency`. For example, USD/TZS = 2,500 means TZS 2,500 per USD 1.

- Direct conversion (base to quote): amount × rate.
- Inverse conversion (quote to base): amount ÷ rate.

The result records the input/output currencies, applied rate, quote convention,
quote date, and source reference. Negative amounts are allowed because cash
flows, liabilities, and signed adjustments may be negative.

## Controls and limitations

- Currency codes must be three-letter uppercase codes.
- FX rates must be finite and strictly positive.
- The requested currency pair must match the supplied direct quote or its inverse.
- Identity conversion preserves the amount and requires the quote to involve that currency.
- No quote discovery, triangulation, bid/ask spread, transaction fee, market close
  selection, stale-rate policy, interpolation, or accounting translation policy is applied.
- Callers must choose an appropriate quote date and source for the use case.
- This engine is arithmetic infrastructure, not a claim that an exchange rate is
  current, executable, or suitable for financial reporting.
