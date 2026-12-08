# Fixed-income independent validation note v1

**Status:** test methodology and numerical cross-checks; no external runtime dependency.
**Scope:** TEI's explicit-cash-flow, annual-effective yield model and supported day-count conventions.

## External engineering reference

QuantLib is an independent design and convention reference, not a runtime dependency and not a source of copied code:

- Bond cash-flow, clean/dirty price and yield interface: https://github.com/lballabio/QuantLib/blob/master/ql/instruments/bond.cpp
- Actual/Actual convention dispatch and ISDA/ISMA distinction: https://github.com/lballabio/QuantLib/blob/master/ql/time/daycounters/actualactual.cpp
- 30/360 US, European, ISDA, NASD and other distinct rules: https://github.com/lballabio/QuantLib/blob/master/ql/time/daycounters/thirty360.cpp
- Project licence: https://www.quantlib.org/license.shtml

QuantLib explicitly distinguishes Actual/Actual ISDA, ISMA/Bond and AFB/Euro variants. Its 30/360 implementation distinguishes USA, European, Bond Basis, ISDA and NASD. TEI must not collapse these into one generic convention or label its ACT/ACT ISDA implementation as coupon-schedule-aware ACT/ACT ISMA.

QuantLib's bond interface also distinguishes clean and dirty price, settlement, accrued amount, compounding and frequency. TEI's current pricing engine is narrower: explicit future cash flows, settlement date, one day-count convention and annual-effective yield. It returns a currency amount, not a quoted price per 100 face value. These are different model contracts, not interchangeable defaults.

## Independent numerical identities

For TEI's annual-effective discounting model:

P(y) = sum(CF_i / (1 + y)^t_i)

The analytic risk measures can be independently checked from repriced values:

- Macaulay duration = -(1 + y) × P'(y) / P(y)
- Modified duration = -P'(y) / P(y)
- Convexity = P''(y) / P(y)

New tests estimate first and second derivatives using central finite differences of separately repriced cash-flow schedules. This checks duration and convexity without reusing the engine's weighted-PV intermediate calculations.

The suite also verifies linear price scaling when all cash flows are multiplied by the same positive amount. This detects accidental per-100 scaling or inconsistent currency units.

## Day-count validation boundary

Existing tests cover ACT/360 and ACT/365 Fixed using actual elapsed days; ACT/ACT ISDA splitting at calendar-year boundaries using 365/366 denominators; 30/360 US end-of-February and 31st-day rules; and rejection of timestamp inputs and reversed date intervals.

These tests are convention-specific. They do not establish that a Tanzanian government security or corporate bond uses any particular convention. That must come from the security terms, auction notice, prospectus or applicable official rule.

## Licence and reuse

No QuantLib code is copied, linked or added as a dependency. The implementation and tests are independently authored in TEI's existing Decimal-based calculation domain. Before future code reuse, verify the exact upstream release, full licence text, notices and dependency obligations. QuantLib has its own published licence; do not assume an SPDX label from package metadata.

## Limitations and next validation steps

- Tests are deterministic software checks, not proof of market convention or production accuracy for a specific instrument.
- No coupon schedule generation, nominal periodic yield, settlement lag, holiday adjustment, ex-coupon rule or amortising schedule is introduced.
- A later instrument-specific benchmark must use verified security terms and an independently sourced cash-flow schedule.
- Any difference against QuantLib must be explained by yield compounding, day-count, settlement, clean/dirty price, cash-flow or rounding conventions before comparing results.
