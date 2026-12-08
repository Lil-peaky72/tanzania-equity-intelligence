# Fixed-income web workspace

The `/fixed-income` workspace connects the existing versioned calculation API
to a user-entered bond cash-flow schedule. It exposes four calculation paths:

- **Bond price** — annual-effective yield, explicit settlement date, future
  cash flows and selected day-count convention.
- **Yield to maturity** — solve the annual-effective yield that reprices an
  observed dirty/invoice price using the same cash-flow schedule.
- **Duration and risk** — Macaulay duration, modified duration, convexity and
  exact one-basis-point DV01.
- **Credit spread risk** — CS01, spread duration and parallel spread shocks
  over a supplied reference yield.

## User-supplied inputs

The user must provide settlement date, each contractual payment date and
amount, and a day-count convention. Rates are decimal fractions (0.12 = 12%).
Cash-flow amounts and dirty prices must use the same currency and units.

The workspace intentionally does not infer coupon frequency, coupon dates,
redemption amount, business-day adjustments, clean/dirty price conversion,
market yields, security identity, issuer credit quality, default probability,
recovery rate or a market curve. It does not retrieve market data or persist
user-entered cash flows.

## Method boundaries

- Bond pricing and YTM use annual-effective yields and the explicit
  ACT/365F, ACT/360, ACT/ACT ISDA or 30/360 US convention.
- YTM is solved with the API's bracketed bisection method and reports
  repriced dirty price, iterations and residual.
- Duration, convexity and DV01 use the same selected cash flows and
  convention; DV01 is an exact one-basis-point repricing loss.
- Credit-spread shocks hold the reference yield constant. This is a parallel
  spread sensitivity analysis, not a full curve or credit-default model.
- API decimal results are retained as strings to avoid binary-float conversion.

## Verification

The workspace uses the existing same-origin calculation API proxy and its
allowlisted calculation paths. Domain calculations and validation remain in
the API; the frontend only collects explicit inputs, submits them, and
presents the returned calculation envelope. Backend domain tests remain the
source of truth for numerical correctness.
