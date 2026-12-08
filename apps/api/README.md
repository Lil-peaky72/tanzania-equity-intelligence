# TEI API

The API is a FastAPI application. Deterministic calculation endpoints are
stateless and call the framework-independent domain engines directly. They do
not retrieve market data, infer assumptions, persist user inputs, or write
issuer evidence.

## Calculation API v1

All calculation routes are under `/api/v1/calculations`:

- `POST /capm`
- `POST /wacc`
- `POST /dcf`
- `POST /ddm/gordon-growth`
- `POST /fixed-income/bond-price`
- `POST /fixed-income/ytm`
- `POST /fixed-income/risk-measures`
- `POST /portfolio/stress`

Rates and returns are decimal fractions (for example, `"0.12"` means 12%).
Monetary inputs must use one consistent currency and valuation-date basis.
Bond calculations require explicit cash-flow dates and a day-count convention.
Decimal outputs are returned as strings to avoid binary floating-point
precision loss in JSON clients. Every response identifies its calculation and
methodology version. Invalid assumptions and unknown request fields are rejected.

Example:

```http
POST /api/v1/calculations/capm
Content-Type: application/json
```

```json
{
  "risk_free_rate": "0.1175",
  "beta": "0.95",
  "equity_risk_premium": "0.0678"
}
```

The API returns a versioned result with decimal strings. See the OpenAPI
document at `/docs` while the service is running.

These endpoints are stateless calculation primitives, not a complete
production identity or persistence layer. Before public deployment, the
hosting boundary must enforce authentication/authorization appropriate to the
product, rate limits, TLS, request-size limits, and operational monitoring.
No production database, secrets, market-data provider, or source-rights policy
is configured or changed by this API layer.

The governance package contains framework-independent evidence, candidate,
validation, review, and versioned-correction rules. There are no issuer-report
write endpoints, authentication dependencies, persistence adapters, or audit
transactions. Do not expose governance write operations as unauthenticated
routes. Corrections are immutable revisions; validation and approval are bound
to a specific revision, and their timestamps must be timezone-aware and chronological.

## Local development

From the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r apps/api/requirements.txt
py -m uvicorn app.main:app --app-dir apps/api --reload --port 8000
```

Health check: http://127.0.0.1:8000/health

Interactive API documentation: http://127.0.0.1:8000/docs

## Tests

```powershell
py -m pytest apps/api/tests
```

No database connection or production secrets are required for the health or
stateless calculation endpoints.


## Calculation service authentication

Every `/api/v1/calculations/*` request requires the `X-TEI-API-Key` header. Configure `TEI_API_SHARED_SECRET` in the API deployment. If it is missing, calculation requests fail closed with HTTP 503; missing or incorrect request credentials return HTTP 401. `/health` remains unauthenticated for health checks.

See [calculation API service authentication](../../docs/security/calculation-api-service-authentication.md) for the web/API environment configuration and security limitations. This shared credential protects service-to-service access only; it does not provide individual user authentication or authorization.
