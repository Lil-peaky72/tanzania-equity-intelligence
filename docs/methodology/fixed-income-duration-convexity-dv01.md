# Fixed-Income Engine — Duration, Convexity, and DV01 v1

**Status:** Pure calculation domain slice. No API, UI, persistence, market-data ingestion, or production integration.  
**Method version:** `1.0.0`

## 1. Scope

Risk measures are calculated from the same explicit positive future cash flows, settlement date, day-count convention, and annual-effective yield used by the bond-pricing engine. Cash flows and schedules are never inferred. Monetary outputs use the cash-flow currency; duration is in years and convexity in years squared.

## 2. Duration

For each cash flow `i`, let `PV_i` be its present value and `t_i` its year fraction from settlement.

`Macaulay Duration = Σ(t_i × PV_i) / Dirty Price`

`Modified Duration = Macaulay Duration / (1 + y)`

The modified-duration relationship is for the annual-effective yield convention in the current pricing engine. It must not be applied unchanged to nominal periodic-compounding yields.

## 3. Convexity

For annual-effective yield and fractional-year discounting:

`Convexity = Σ(t_i × (t_i + 1) × PV_i) / (Dirty Price × (1 + y)²)`

This is the second-derivative convexity measure corresponding to the engine's annual-effective discount function. It is not a callable-bond or option-adjusted convexity measure.

## 4. DV01

DV01 is calculated as the exact positive dirty-price decline after increasing annual-effective yield by one basis point (0.0001), with the same cash-flow schedule and day-count convention:

`DV01 = Price(y) − Price(y + 0.0001)`

This is a one-basis-point finite repricing, not merely the linear approximation `Price × Modified Duration × 0.0001`. The latter may be shown separately by a future presentation layer, but is not substituted for the exact repricing here.

## 5. Limitations

- Positive future cash flows only; no negative cash flows, embedded options, calls, puts, sinking funds, or prepayment behaviour.
- Annual-effective yield only; nominal periodic yield conventions require a separately versioned model.
- No key-rate duration, partial DV01, curve bumping, spread duration, option-adjusted duration, or scenario probability assumptions.
- No settlement calendars, coupon schedule generation, market-data retrieval, or rounding.

## 6. Lineage

Carry instrument identifier, valuation and settlement dates, currency, cash-flow schedule/version, day-count convention, yield convention, source/evidence references, method version, raw risk measures, bump size, and presentation rounding policy.
