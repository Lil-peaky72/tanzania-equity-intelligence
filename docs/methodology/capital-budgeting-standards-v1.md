# Capital Budgeting Methodology v1

**Status:** Initial deterministic calculation standard  
**Rates:** Decimal fractions (0.10 = 10%)  
**Timing:** Equally spaced periods; period zero is the valuation date

## Net present value (NPV)

For cash flows CF_t and periodic discount rate r:

NPV = sum from t=0 to N of CF_t / (1+r)^t

The initial investment is entered as a negative period-zero cash flow and is included in NPV. The caller must ensure that the rate frequency matches the cash-flow interval. This function does not convert annual rates to monthly or other periodic rates.

## Modified internal rate of return (MIRR)

MIRR discounts all negative cash flows to period zero using the finance rate, compounds all positive cash flows to period N using the reinvestment rate, then solves:

MIRR = (FV of positive cash flows / absolute PV of negative cash flows)^(1/N) - 1

At least one positive and one negative cash flow are required. Separate finance and reinvestment rates are mandatory. MIRR is used instead of a conventional IRR solver in this initial version to avoid silently selecting one root when non-conventional cash flows can produce multiple IRRs.

## Simple and discounted payback

Payback is the first period in which cumulative cash flows recover the initial outlay. The recovery period is linearly interpolated within that period. This assumes cash flows accrue evenly during the recovery period and must be disclosed with the result.

Discounted payback first discounts each cash flow to period zero using the supplied periodic discount rate, then applies the same recovery rule. If cumulative cash flow never recovers, the result is None, not zero or a fabricated terminal period.

## Controls and limitations

- Inputs must be finite Decimal values.
- Rates must be greater than -100%.
- At least two cash-flow observations are required.
- Cash flows must be equally spaced and use a consistent currency and valuation-date basis.
- NPV and discounted payback use the same periodic discounting convention.
- No taxes, depreciation, working-capital schedules, financing schedules, inflation conversion, or irregular-date discounting are inferred.
- No project ranking, probability assignment, forecast, or investment recommendation is generated.
- Monetary rounding is left to the presentation layer; calculations preserve Decimal outputs.
- This module does not establish whether an investment is suitable or financially viable.
