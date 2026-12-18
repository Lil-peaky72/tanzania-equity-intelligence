# Frontend Open-Source Benchmark and Attribution

## Repositories inspected

- TradingView `lightweight-charts`: `https://github.com/tradingview/lightweight-charts`
- Jason Poindexter `monoth`: `https://github.com/jpoindexter/monoth`
- `vghulyan/portfolio-dashboard`: `https://github.com/vghulyan/portfolio-dashboard`
- `Viprasol/react-fintech-dashboard`: repository unavailable/not found as of 2026-12-07
- `tvtrvn/portfolio-analytics-dashboard`: `https://github.com/tvtrvn/portfolio-analytics-dashboard`

## Source review

### TradingView Lightweight Charts

Studied:

- `src/api/create-chart.ts`
- `src/api/chart-api.ts`
- `src/api/series-api.ts`
- `website/src/components/tutorials/advanced-react-example.jsx`
- `LICENSE`

TEI uses the upstream npm package as a dependency and provides its own thin React wrapper:
`apps/web/src/components/tei-line-chart.tsx`. No chart-library source code was copied.

License: Apache License 2.0. The chart's built-in TradingView logo is disabled
(`layout.attributionLogo: false`); the licence's attribution requirement is met by
the repository-root `NOTICE` file and a text credit with a link to
`https://www.tradingview.com/` in the application sidebar footer
(`apps/web/src/components/tei-app-shell.tsx`), which appears on every page. Do not
remove that credit while the logo is disabled.

### Monoth

Studied:

- `src/components/layout/DashboardLayout.tsx`
- `src/components/layout/PanelGrid.tsx`
- `src/components/layout/PanelWrapper.tsx`
- `src/components/charts/LightweightChart.tsx`
- `src/components/common/LoadingSpinner.tsx`
- `src/stores/`, `src/hooks/`, `src/services/api/`, and `src/components/panels/`

TEI adapted the general composition pattern of dense responsive panels and explicit
panel loading boundaries. No source file or proprietary branding was copied.

License: MIT; `Copyright (c) 2025 Jason Poindexter`.

### Portfolio Dashboard

Studied:

- `src/pages/Dashboard.tsx`
- `src/components/AllocationDonut.tsx`
- `src/components/PositionsTable.tsx`
- `src/components/HistoricalChart.tsx`
- `src/components/Skeleton.tsx`
- `src/portfolio/valuation.ts`
- `src/portfolio/history.ts`
- `src/portfolio/range.ts`
- `src/api/portfolioApi.ts`

TEI did not copy implementation code because no licence file was found in the
inspected repository. Allocation and loading concepts informed TEI's existing
portfolio-risk UX only.

### React Fintech Dashboard

The requested repository returned `404 Repository not found` and could not be
inspected or cloned. No code was reused.

### Portfolio Analytics Dashboard

Studied:

- `frontend/src/pages/Dashboard.tsx`
- `frontend/src/components/common/DataTable.tsx`
- `frontend/src/components/common/LoadingSpinner.tsx`
- `frontend/src/components/common/ErrorState.tsx`
- `frontend/src/components/layout/Sidebar.tsx`
- `frontend/src/components/layout/Header.tsx`
- `frontend/src/components/charts/PerformanceChart.tsx`
- `frontend/src/store/`

TEI adapted institutional UX concepts such as period selection, separate loading and
error states, sortable tabular holdings, and KPI-row composition. No source file or
branding was copied. No licence file was found in the inspected repository.

## Attribution and licence boundary

The only third-party implementation integrated into TEI is
`lightweight-charts`, installed from npm under Apache License 2.0. Monoth is MIT
licensed, but TEI copied no code from that repository. The two other dashboard
repositories had no discoverable licence file, so TEI does not copy or redistribute
their source. The requested React Fintech Dashboard repository was unavailable.
