# Fixed-income credit-spread sensitivity

## Purpose

This domain isolates credit-spread risk for a bond with explicitly supplied
future cash flows. It complements (but does not replace) the existing interest
rate duration, convexity and DV01 calculations.

## Model

The caller supplies a reference yield and a credit spread, both as annual
decimal rates. The base yield is:

Base yield = reference yield + credit spread

For a parallel spread shock, the reference yield and contractual cash flows
are held constant and the bond is repriced using the existing explicit
cash-flow pricing engine.

CS01 is the positive currency price loss after a one-basis-point spread
widening. Spread duration is approximated as:

Spread duration = CS01 / (base dirty price × 0.0001)

Scenario P&L and return are calculated from the repriced dirty price relative
to the base dirty price.

## Interpretation and limits

- A positive spread shock widens spreads and ordinarily reduces price.
- A negative spread shock tightens spreads and ordinarily increases price.
- This is a parallel spread-shock model, not a calibrated credit curve.
- It does not estimate probability of default, loss given default, expected
  credit loss, rating migration, liquidity premium or recovery value.
- It does not model benchmark-rate changes simultaneously; those require a
  separate rate scenario.
- Cash flows, reference yield, credit spread, currency and scenario shocks
  must be supplied by the caller and have consistent units.
- No DSE or Tanzanian issuer market data is embedded or inferred.

The implementation uses TEI's existing deterministic Decimal-based bond
pricing and day-count conventions; it introduces no new external dependency.
