# Discounted Cash Flow (DCF) — Methodology v1

**Status:** Deterministic domain implementation; no API, UI, or data integration yet.  
**Model:** Enterprise FCFF DCF with Gordon-growth terminal value.  
**Method version:** `1.0.0`

## 1. Explicit forecast period

Forecast free cash flows to the firm (FCFF) are discounted at each period end:

\[
PV(FCFF_t)=\frac{FCFF_t}{(1+WACC)^t}
\]

This version assumes equally spaced annual periods and end-year cash flows. It does not apply a mid-year convention, partial-year stubs, or irregular dates.

## 2. Terminal value

At the end of the final explicit forecast year:

\[
TV_n=\frac{FCFF_n(1+g)}{WACC-g}
\]

The terminal value is discounted to the valuation date using the final explicit period discount factor. WACC must be greater than terminal growth. Terminal-year FCFF must be positive for this Gordon-growth implementation. The model does not infer a sustainable margin, growth rate, or reinvestment requirement.

## 3. Enterprise-to-equity bridge

\[
EV=\sum_{t=1}^{n}PV(FCFF_t)+PV(TV_n)
\]

\[
Equity\ Value=EV-Net\ Debt-Other\ Claims+NonOperating\ Assets
\]

Net debt is defined as interest-bearing debt less cash and cash equivalents. Positive net debt reduces equity value; net cash is negative net debt and increases it. Other claims are subtracted and non-operating assets are added. The caller must avoid double counting items already reflected in FCFF or enterprise value.

\[
Value\ per\ Share=\frac{Equity\ Value}{Diluted\ Shares}
\]

Diluted shares must use a consistent share-class, date, and corporate-action basis.

## 4. Numeric and data conventions

- Monetary values and cash flows use Python `Decimal`.
- Rates are annual decimal fractions; `0.10` means 10%.
- All monetary inputs must use the same currency and valuation-date basis.
- No presentation rounding is performed by the domain function.
- Negative interim FCFF is permitted; terminal-year FCFF must be positive.
- The function does not select WACC, terminal growth, net debt, shares, or forecast cash flows.

## 5. Required lineage for future integrations

A valuation record should preserve model version, valuation date, currency, each annual forecast, source observation IDs, analyst assumption labels, WACC components and provenance, terminal growth rationale, debt/cash bridge components, diluted share count and source, and the exact unrounded outputs. Published outputs must not silently consume unapproved observations.

## 6. Limitations

This is an enterprise FCFF model, not an equity FCFE model. It does not implement mid-year discounting, exit multiples, multi-stage terminal growth, scenario probability weighting, lease-liability policy, minority-interest policy, preferred equity, tax-loss limitations, or automated statement normalization. These choices require explicit methodology decisions before expansion.
