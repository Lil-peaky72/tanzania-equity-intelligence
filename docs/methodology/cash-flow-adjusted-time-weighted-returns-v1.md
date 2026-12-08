# Cash-flow-adjusted time-weighted portfolio returns v1

## Method

For each cash-flow-bounded holding period, TEI calculates:

    1 + r = (ending market value + external outflows at end)
            / (beginning market value + external inflows at start)

Period returns are geometrically linked:

    R = product(1 + r_i) - 1

This follows the daily cash-flow timing convention documented by Portfolio
Performance: external inflows are treated at the beginning of the period and
external outflows at the end. Deposits and withdrawals are neutralized so
they do not masquerade as investment performance.

## Required boundaries

Every external flow must be a boundary between holding periods, or be assigned
to the explicit beginning/end convention of the supplied period. If a material
flow occurs mid-period, the caller must provide a valuation at that boundary
and split the holding period. The function does not estimate an intraperiod
valuation or silently apply Modified Dietz.

## Interpretation and limitations

- This is time-weighted return, not money-weighted IRR.
- Beginning inflows and end outflows are non-negative magnitudes.
- Values must use one consistent reporting currency and valuation basis.
- Each period must have a positive beginning value plus beginning inflows.
- Period-end dates must be strictly increasing.
- No market-data retrieval, FX conversion, cash-flow classification,
  persistence, or source-rights assessment is performed.

## Reference

Portfolio Performance Manual, "Time-Weighted Rate of Return":
https://help.portfolio-performance.info/en/concepts/performance/time-weighted/

The implementation adapts the documented methodology to TEI Decimal-based
calculation domains; it does not copy the project source code.
