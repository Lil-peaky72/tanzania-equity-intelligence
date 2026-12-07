# TEI API

The API is a FastAPI application. Domain modules will be added behind explicit service and repository boundaries as the data-governance model is approved.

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
