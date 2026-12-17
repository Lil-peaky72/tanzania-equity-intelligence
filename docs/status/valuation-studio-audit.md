# Valuation Studio Mandatory Repository Audit

## Existing and accessible

- **DCF:** FCFF discounted-cash-flow engine, reproducible provenance envelope, WACC, terminal growth, sensitivity/scenario domain functions, and `/equity-valuation`.
- **DDM:** Gordon-growth and multistage DDM domain engines, plus Gordon-growth sensitivity/scenario functions. `/equity-valuation` is DCF-only; the DDM Gordon endpoint exists, but there is no dedicated DDM page.
- **Cost of capital:** CAPM and WACC engines with `/cost-of-capital`.
- **Relative valuation:** P/E, P/B, P/S and enterprise-value multiples, peer median multiples, and implied-share-price calculations exist behind `/api/v1/calculations/equity/*`; no dedicated frontend workspace is exposed.
- **IRR:** Dated money-weighted return/XIRR exists with `/portfolio/xirr` and `/portfolio-returns`. MIRR and NPV also exist as backend engines.
- **Sensitivity/scenario:** DCF and DDM sensitivity and scenario domain functions exist, but the HTTP/UI exposure is incomplete.
- **Valuation provenance/history:** Deterministic DCF provenance and immutable owner-scoped `research_calculation_runs` snapshots exist for signed-in research projects.
- **Recommendations:** A 70%-coverage rule-based recommendation engine exists and can consume DCF evidence, with source/timestamp/currency metadata.

## Implemented but hidden or disconnected

- DDM multistage and two-stage-style explicit dividend schedules.
- Relative trading multiples and comparable-company median valuation.
- DDM/DCF sensitivity and scenario domain functions.
- DCF/DDM calculation records in the shared research calculation-run table.
- XIRR, which is placed under Portfolio Returns rather than Valuation Studio.

## Partially implemented

- Valuation Studio is not a single navigation/workspace.
- DDM and relative valuation lack complete frontend workflows.
- Valuation history is tied to research projects and has no unified cross-method valuation view.
- IRR lacks a valuation-workspace presentation for initial investment, dividends and selling proceeds.
- Recommendation handoff currently exposes DCF most directly; DDM and relative evidence are not first-class in the handoff.

## Genuine gaps

- A dedicated asset-based valuation calculation and UI.
- A unified Valuation Studio route and grouped sidebar.
- HTTP exposure for multistage DDM and DDM sensitivity.
- Unified in-product valuation history/comparison view.
- Explicit DDM recommendation handoff adapter.

No duplicate valuation tables or migrations are required; existing
`research_calculation_runs` is the shared immutable, owner-scoped valuation
history structure.
