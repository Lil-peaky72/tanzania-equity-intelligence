# Fixed-Income Engine — Explicit Cash-Flow Pricing and YTM v1

**Status:** Pure calculation domain slice. No API, UI, persistence, market-data ingestion, or production integration.  
**Method version:** `1.0.0`

## 1. Scope and inputs

The caller supplies settlement date, a strictly date-ordered list of future cash flows, each payment date and currency amount, and one supported day-count convention from the day-count engine. The schedule is not inferred from coupon frequency, maturity, instrument type, or market convention.

All cash-flow amounts and yields use `Decimal`. Cash flows must be strictly positive. This restriction ensures price is a strictly decreasing function of yield and gives the solver a unique root.

## 2. Yield convention

Yield is an **annual effective rate**, expressed as a decimal fraction (for example, `0.10` means 10%). The model discounts each cash flow using:

`PV_i = CF_i / (1 + y)^{t_i}`

where `t_i` is the year fraction from settlement to the payment date under the explicitly selected day-count convention. Yield must be greater than -100%.

This is not a nominal annual yield compounded semi-annually or quarterly. Such quoted-yield conventions require a separate, explicitly specified model and must not be silently substituted.

## 3. Bond dirty price

`Dirty Price = Σ PV_i`

The output is a currency amount in the same units as the supplied cash flows. The function does not convert quoted prices per 100 of par, round monetary values, or calculate accrued interest. For clean-price comparison, calculate accrued interest separately and apply the documented clean/dirty relationship from the day-count slice.

## 4. Yield to maturity

The solver accepts a positive dirty price and the same explicit future cash flows. It uses bracketed bisection on the annual-effective yield, expanding the upper yield bound until the price is bracketed. It returns the solved yield, repriced dirty price, iteration count, and price residual.

The solver uses a price tolerance supplied by the caller (default `1e-20`) and a maximum iteration count (default 256). The lower search boundary is just above -100%; extreme prices outside the supported numerical range are rejected rather than silently approximated.

## 5. Limitations

- No coupon schedule generation, coupon frequency inference, stub periods, ex-coupon rules, settlement lag, business-day adjustment, or holiday calendar.
- No market-specific nominal yield, bond-equivalent yield, money-market yield, or periodic compounding convention.
- No negative or zero cash flows, amortising principal with non-positive components, floating-rate resets, embedded options, calls, puts, sinking funds, or default/recovery modelling.
- No clean-price-to-dirty-price conversion inside the pricing function; use the separately versioned accrued-interest calculation.
- No input data retrieval or assumption generation.

## 6. Required lineage for future integration

Carry instrument identifier, valuation and settlement dates, currency, explicit cash-flow schedule/version, day-count convention, yield convention, input source/evidence references, method version, raw outputs, solver tolerance/iterations, and presentation rounding policy.
