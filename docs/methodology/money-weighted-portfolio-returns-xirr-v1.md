# Money-weighted portfolio returns (XIRR) v1

## Methodology

The money-weighted return is the annualized discount rate that sets the
present value of dated investor cash flows to zero:

    0 = sum_i CF_i / (1 + r) ^ ((date_i - date_0) / 365)

Cash flows are expressed from the investor perspective: contributions are
negative; distributions and terminal portfolio value are positive. The
implementation uses actual calendar days over a fixed 365-day denominator,
then calculates the non-annualized since-inception return as:

    (1 + annualized_XIRR) ^ (elapsed_days / 365) - 1

Same-day flows are aggregated. The final dated net flow must be positive and
represents terminal proceeds or portfolio value.

## Root policy and limitations

IRR equations can have multiple roots when cash-flow signs change more than
once. To avoid selecting an arbitrary answer, this implementation supports
only conventional series with exactly one sign transition after same-day
aggregation. Other patterns fail closed and require a separately reviewed
method. The numerical solver brackets the root and uses Decimal bisection.

This is a portfolio-level money-weighted measure, not a manager skill measure.
It complements, rather than replaces, time-weighted return. The GIPS Standards
Handbook explains that TWR neutralizes external cash-flow effects, while MWR
reflects their timing and size. GIPS presentation requirements depend on the
firm/asset-owner context; TEI does not claim GIPS compliance.

## Reference

GIPS Standards Handbook for Firms, Provision 1.A.35–1.A.36 and discussion of
money-weighted returns:
https://www.gipsstandards.org/standards/gips-standards-for-firms/gips-standards-handbook-for-firms/

GIPS Standards Handbook for Asset Owners, Provision 22.A.22–22.A.23:
https://www.gipsstandards.org/standards/gips-standards-for-asset-owners/gips-standards-handbook-for-asset-owners/

The implementation adapts the public methodology to TEI Decimal-based
calculation conventions; it does not copy third-party source code.



## API integration

The stateless endpoint `POST /api/v1/calculations/portfolio/xirr` accepts dated investor-perspective cash flows and returns the annualized XIRR, since-inception return, elapsed days, cash-flow count, and day-count basis. The web application exposes it through the same-origin `postPortfolioXirr` client. Inputs are supplied by the caller; this endpoint does not load account transactions or persist portfolio history.
