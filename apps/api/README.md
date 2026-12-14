# TEI API

The API is a FastAPI application. Deterministic calculation endpoints are stateless and call the framework-independent domain engines directly. The authenticated issuer-report workflow is a separate, stateful service boundary.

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

Rates and returns are decimal fractions (for example, `"0.12"` means 12%). Monetary inputs must use one consistent currency and valuation-date basis. Bond calculations require explicit cash-flow dates and a day-count convention. Decimal outputs are returned as strings to avoid binary floating-point precision loss in JSON clients. Every response identifies its calculation and methodology version. Invalid assumptions and unknown request fields are rejected.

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

The API returns a versioned result with decimal strings. See the OpenAPI document at `/docs` while the service is running.

## Calculation service authentication

Every `/api/v1/calculations/*` request requires the `X-TEI-API-Key` header. Configure `TEI_API_SHARED_SECRET` in the API deployment. If it is missing, calculation requests fail closed with HTTP 503; missing or incorrect request credentials return HTTP 401. `/health` remains unauthenticated for liveness checks.

This shared credential protects service-to-service access only; it does not provide individual user authentication or authorization. See [calculation API service authentication](../../docs/security/calculation-api-service-authentication.md).

## Authenticated issuer-report workflow

The issuer-report workspace has an authenticated API workflow for report listing and registration, private evidence intake, manual extraction runs, observation candidates, immutable revisions, validation history, maker-checker review, and approved-observation retrieval. The browser signs in through Supabase Auth; the API enforces role and issuer scope. Validation and approval are bound to the exact candidate revision, and a separate validator/reviewer is required for the respective transitions.

The routes are not automatically production-ready merely because they exist. Durable adapters and infrastructure must be configured and pass the readiness probe before serving live governed records. The API fails closed when required dependencies are unavailable:

- `TEI_DATABASE_URL`: durable PostgreSQL connection.
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY`: server-side Auth/role lookup and private Storage access. The service-role key must never be exposed to the browser.
- `TEI_CLAMD_HOST` (and optional port/timeout): private-network ClamAV daemon.
- `TEI_WEB_ORIGINS`: comma-separated exact web origins; no wildcard.
- Browser deployment: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, and `NEXT_PUBLIC_TEI_API_URL`.

The workflow exposes `POST /api/v1/issuer-reports/{report_id}/valuations/dcf` and `GET /api/v1/issuer-reports/{report_id}/valuations`. The FCFF DCF bridge reads only currently approved observations and requires explicit concept-code mappings for historical free cash flow, net debt, and diluted shares. The request must match the report period, reporting currency, and declared units; scales are converted only for documented units/thousands/millions/billions labels. Forecast growth rates, WACC, and terminal growth are analyst-supplied decimal fractions. The API persists canonical input/result snapshots and selected source lineage to an append-only `tei_valuation_runs` table in the same transaction as the audit event; the GET route returns issuer-scoped run history. Apply migration `20261214000100_tei_valuation_run_snapshots.sql` before deploying this API change. See [Approved-observation DCF bridge](../../docs/valuation/approved-observation-dcf-bridge.md).

The web application stores Supabase access and refresh tokens in secure, HttpOnly cookies and refreshes the session server-side. Evidence uploads are subject to the service size limit, SHA-256 hashing, private-bucket verification, and a clean malware-scan verdict. Evidence rights remain unassessed until reviewed; upload does not grant permission to publish or redistribute source material.

`GET /health` is a liveness check. `GET /ready` is the dependency readiness probe and should return HTTP 200 only when the durable workflow service, PostgreSQL, private evidence bucket, and malware scanner are ready. A successful frontend build does not establish API readiness.

## Deployment and security boundaries

The API calculation service and authenticated issuer workflow have distinct security requirements. Before public operation, configure TLS, appropriate authentication and authorization, rate limits, request-size limits, CORS allow-lists, and operational monitoring. Keep database URLs, service-role credentials, and API shared secrets server-side. Do not commit credentials or production environment files.

No production database migration, bucket creation, secret, ClamAV deployment, or production environment change is performed by this repository guide. Those are separate operator-approved deployment steps. See [Live issuer-report workspace](../../docs/frontend/live-issuer-report-workflow.md).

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

The stateless calculation tests do not require production credentials or a hosted database. Workflow integration tests must use isolated test infrastructure and must not point at production resources.
