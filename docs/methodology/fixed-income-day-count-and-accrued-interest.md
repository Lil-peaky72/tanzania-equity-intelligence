# Fixed-Income Engine — Day Count and Accrued Interest v1

**Status:** Pure calculation domain slice. No API, UI, persistence, market-data ingestion, or production integration.  
**Method version:** `1.0.0`

## 1. Numeric and date conventions

- Monetary values use `Decimal`; binary floating-point values are rejected.
- Coupon rates are annual decimal fractions (for example, `0.12` means 12%).
- Dates are calendar dates, not timestamps. Intervals are start-inclusive and end-exclusive.
- No output rounding is performed.
- Callers must supply dates, currency, face value, coupon rate, and convention explicitly.

## 2. Supported day-count conventions

### Actual/360

Actual calendar days divided by 360.

### Actual/365 Fixed

Actual calendar days divided by 365, including intervals containing leap days.

### Actual/Actual ISDA

The interval is split at calendar-year boundaries. Days in each year are divided by 365 or 366 according to whether that calendar year is a leap year. The segment fractions are summed.

This is specifically Actual/Actual ISDA; it is not Actual/Actual ICMA (Bond), AFB, or an assumed exchange-specific variant.

### 30/360 US

Uses a US/NASD-style 30/360 adjustment for 31st days and end-of-February dates. It must not be treated as interchangeable with 30E/360, 30E/360 ISDA, or other market-specific variants.

## 3. Accrued interest

The function requires the previous coupon date, settlement date, and next coupon date. Settlement must lie within the supplied coupon period, including the previous coupon date and excluding the next coupon date.

`Accrued Interest = Face Value × Annual Coupon Rate × Year Fraction(previous coupon date, settlement date)`

The year fraction uses the explicitly selected convention. This function does not infer coupon frequency, generate schedules, adjust business days, or handle ex-coupon periods, irregular stubs, amortisation, floating-rate resets, or payment-date settlement rules. Users must not substitute this implementation for a contract-specific convention without review.

## 4. Clean and dirty price

`Dirty (Invoice) Price = Clean Price + Accrued Interest`

The function treats prices as currency amounts, not quoted prices per 100 of par. Any quoted-price scaling must be performed explicitly by the caller.

## 5. Validation and exclusions

- Face value must be positive; annual coupon rate cannot be negative.
- Dates must be ordered.
- Clean price and accrued interest cannot be negative.
- All numeric inputs must be finite Decimals.
- No settlement calendar, market quote, bond terms, or day-count convention is inferred.
- Yield-to-maturity, coupon schedules, compounding frequency, duration, convexity, DV01, and bond cash-flow pricing are separate future slices.

## 6. Required lineage for future application integration

Persist or carry through the instrument identifier, valuation and settlement dates, currency, face value, coupon rate, coupon schedule version, convention identifier, source/evidence references, input provenance, method version, raw outputs, and any presentation rounding policy.
