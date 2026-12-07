# Dividend Discount Model (DDM) — Methodology v1

**Status:** Deterministic domain implementation; no API, UI, or data integration yet.  
**Method version:** `1.0.0`

## 1. Gordon growth model

For a constant-growth dividend stream:

\[
P_0 = \frac{D_1}{K_e-g}
\]

- \(D_1\) is the expected dividend per share in the next annual period.
- \(K_e\) is the required return on equity.
- \(g\) is the perpetual annual dividend growth rate.

The implementation requires \(K_e>0\), \(g>-100\%\), and \(K_e>g\). The supplied dividend is D1, not the historical last dividend D0.

## 2. Multi-stage model

The caller supplies explicit annual dividends \(D_1,\ldots,D_n\). Each is discounted at year-end:

\[
PV(D_t)=\frac{D_t}{(1+K_e)^t}
\]

At the end of year n, the stable-growth terminal value is:

\[
TV_n=\frac{D_n(1+g)}{K_e-g}
\]

The valuation-date price is:

\[
P_0=\sum_{t=1}^{n}\frac{D_t}{(1+K_e)^t}
+\frac{TV_n}{(1+K_e)^n}
\]

This supports two-stage and multi-stage schedules through an explicit annual dividend sequence followed by one stable-growth terminal phase. It does not invent or extrapolate the explicit dividends.

## 3. Numeric and data conventions

- Dividend amounts are per-share amounts in one currency.
- Rates are annual decimal fractions; `0.10` means 10%.
- Inputs and outputs use Python `Decimal`; no presentation rounding is applied.
- Negative dividends are rejected; zero interim dividends are permitted.
- The final explicit dividend must be positive for the Gordon terminal value.
- Dividends are assumed to occur at each year-end.
- The model does not infer payout ratios, growth, dividend dates, or required return.

## 4. Limitations and lineage

This version does not support irregular payment dates, quarterly discounting, preferred-share claims, changing share classes, buybacks, special dividends, finite-life securities, or probability-weighted scenarios. A future valuation record should preserve the model version, valuation date, currency, dividend forecast by period, source observation IDs, analyst assumptions, required-return components and provenance, terminal-growth rationale, and unrounded outputs.

The caller must ensure that dividend forecasts and required return are consistent with the same currency, nominal/real basis, and annual period.
