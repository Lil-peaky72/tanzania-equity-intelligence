# TEI API

The API is a FastAPI application. Domain modules will be added behind explicit service and repository boundaries as the data-governance model is approved.

The governance package currently contains framework-independent evidence, candidate,
validation, review, and versioned-correction rules. There are no issuer-report write
endpoints, authentication dependencies, persistence adapters, or audit transactions.
Corrections are immutable revisions; validation and approval are bound to a specific
revision, and their timestamps must be timezone-aware and chronological.
Do not expose these domain functions as unauthenticated write routes. Production API
integration is blocked on the identity, authorization, evidence-storage, persistence,
and transaction decisions described in the Phase 3 workflow design.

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

No database connection or production secrets are required for the health endpoint.
