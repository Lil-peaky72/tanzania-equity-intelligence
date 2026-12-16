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

### Buy/Hold/Sell recommendation

| Route | Purpose |
|---|---|
| `POST /recommendation` | Rule-based recommendation from explicitly supplied, dated outputs of existing TEI calculations |

Inputs include issuer identity and an `as_of` timestamp. Each optional category requires its full metric set, an `observed_at` timestamp no later than `as_of`, and a source reference:

- Valuation (35%): `valuation_upside_pct`, or the DCF value/current-share-price bridge described below.
- Financial quality (25%): `return_on_equity_pct` and `debt_to_equity`.
- Dividends (15%): `dividend_yield_pct`.
- Market trend (10%): `price_trend_pct`, the observed 90-day price return.
- Liquidity/risk (15%): `zero_trading_day_ratio` as a fraction from 0 to 1, and `amihud_illiquidity_per_tzs_million`.

The percentage inputs are percentage points (for example, `12.5` means 12.5%), not decimal fractions. The engine returns category scores, explicit factor and action thresholds, explanations, source-linked supporting metrics, methodology version, data coverage, and confidence. Confidence is the share of total factor weight with complete inputs, not a probability of return. Valuation and financial quality are required, and at least 70% of factor weight must be covered to produce an action. Scores are weighted means normalized over the covered categories. Action bands are BUY at 75 or above, HOLD from 45 to below 75, and SELL below 45; otherwise the result is INSUFFICIENT DATA with no total score. The endpoint does not fetch, infer, or persist input data.

The valuation input may instead include `valuation_fair_value_per_share`,
`valuation_current_share_price`, `valuation_currency_code`,
`valuation_price_observed_at`, and `valuation_price_source_reference`.
When supplied together with the DCF output timestamp and source reference, the
engine derives the upside using Decimal arithmetic and returns the fair value,
market quote, timestamps, and both source references as supporting metrics.
The DCF and liquidity workspaces offer a same-tab handoff to this center;
handoff data is removed from session storage when read. A DCF handoff still
requires the user to provide the current market price and its source.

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
