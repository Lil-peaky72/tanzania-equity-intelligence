# TEI Calculation API v1 — Endpoint Catalogue

**Status:** API contract reference for the current stateless FastAPI implementation.  
**Base path:** `/api/v1/calculations`  
**Precision:** financial decimal inputs are JSON strings where possible; decimal outputs are serialized as strings.  
**Persistence:** none. Requests and results are not saved by this service.

## General contract

- Send JSON to the listed `POST` routes.
- Unknown request fields are rejected.
- Domain validation failures return HTTP 422.
- The response envelope contains `calculation`, `methodology_version`, and `result`.
- Dates use ISO `YYYY-MM-DD`.
- Rates and returns are decimal fractions (for example, `0.12` means 12%).
- Inputs are explicit analyst/source values. The API does not retrieve market data, infer missing assumptions, or fabricate issuer figures.
- Preserve the returned methodology version and exact request inputs in any saved research calculation record.

## Existing core endpoints

| Route | Purpose |
|---|---|
| `POST /capm` | CAPM cost of equity |
| `POST /wacc` | Weighted average cost of capital |
| `POST /dcf` | Discounted cash-flow valuation |
| `POST /ddm/gordon-growth` | Gordon-growth dividend discount valuation |
| `POST /fixed-income/bond-price` | Bond clean/dirty price under explicit day-count convention |
| `POST /fixed-income/ytm` | Solve yield to maturity from dated cash flows and dirty price |
| `POST /fixed-income/risk-measures` | Duration, convexity and DV01 risk measures |
| `POST /fixed-income/credit-spread-risk` | CS01, spread duration and named spread shocks |
| `POST /portfolio/stress` | Hypothetical or sourced historical portfolio stress scenarios |

## Extended endpoints

### Capital budgeting

| Route | Required inputs |
|---|---|
| `POST /capital-budgeting/npv` | `cash_flows[]`, `discount_rate` |
| `POST /capital-budgeting/mirr` | `cash_flows[]`, `finance_rate`, `reinvestment_rate` |
| `POST /capital-budgeting/payback` | `cash_flows[]` |
| `POST /capital-budgeting/discounted-payback` | `cash_flows[]`, `discount_rate` |

Cash flows are equally spaced, with period zero as the initial valuation date.

### Academic statistics

| Route | Required inputs |
|---|---|
| `POST /academic/descriptive-statistics` | `observations[]` |
| `POST /academic/correlation` | `x_observations[]`, `y_observations[]` |
| `POST /academic/regression` | `x_observations[]`, `y_observations[]` |

Paired series must already be aligned and in the same observation order. Correlation and OLS do not establish causality.

### Equity trading comparables

| Route | Required inputs |
|---|---|
| `POST /equity/trading-multiples` | `share_price`, `diluted_shares`, `net_debt`, `revenue`, `ebitda`, `net_income`, `book_equity` |
| `POST /equity/peer-multiple` | `peer_multiples[]` |
| `POST /equity/implied-share-price` | `selected_multiple`, `target_financial_metric`, `diluted_shares` |

EV multiples require a separate EV-to-equity bridge; do not pass EV/EBITDA or EV/Sales to the equity implied-price endpoint.

### Financial statements and earnings quality

| Route | Purpose |
|---|---|
| `POST /financial-statements/analyze` | Common-size analysis and balance-sheet equation check |
| `POST /financial-statements/compare` | Horizontal comparison of like-duration, same-currency periods |
| `POST /earnings-quality/analyze` | Accrual, cash-conversion and cash-margin indicators |
| `POST /earnings-quality/compare` | Revenue/receivables/inventory growth comparison |

Each period request requires dates, duration, currency, source reference and explicitly reported line items. Missing values remain null; they are not zero-filled.

### FX translation

| Route | Purpose |
|---|---|
| `POST /fx/translate` | Direct or inverse conversion using an explicitly supplied sourced FX quote |

The quote must identify base currency, quote currency, rate, as-of date and source reference. No rate is retrieved or selected automatically.

### Portfolio and benchmark analytics

| Route | Purpose |
|---|---|
| `POST /portfolio/return-statistics` | Mean, sample volatility, downside deviation and maximum drawdown |
| `POST /portfolio/covariance` | Covariance and correlation matrices |
| `POST /portfolio/risk` | Portfolio variance, volatility and Euler risk contributions |
| `POST /portfolio/annualize` | Arithmetic return and volatility annualization at explicit frequency |
| `POST /benchmark/performance` | Beta, Jensen alpha, Sharpe, Sortino, Treynor, tracking error and information ratio |

Return series must be simple periodic returns, aligned by date/order and comparable in currency and return basis. The API does not align calendars, adjust corporate actions, or convert currencies.

## Not currently exposed by this API

The repository contains other domain capabilities and data-governance models that are not automatically available as HTTP endpoints. In particular, market-data provider contracts are integration interfaces, not live provider adapters. Evidence review, issuer report intake, observation approval, thesis persistence, authentication and saved projects are not made persistent by these calculation routes.

Do not make the frontend call an unimplemented endpoint or present local demo values as live server results. Confirm endpoint availability in the OpenAPI document at `/docs` for the deployed API before enabling a feature.

## Deployment boundary

The web application should call the API through a server-side proxy. Keep `TEI_API_BASE_URL` server-side; do not expose service URLs or credentials through public client configuration. Before public production use, the API needs a gateway providing TLS, authentication/authorization appropriate to the deployment, rate limits, payload limits and monitoring.
