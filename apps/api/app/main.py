from datetime import UTC, datetime
import os
import secrets
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.api.calculations import router as calculations_router
from app.api.extended_calculations import router as extended_calculations_router
from app.api.issuer_reports import router as issuer_reports_router
from app.api.market_data import router as market_data_router
from app.application.market_data.postgres import PostgresMarketDataImportStore
from app.application.issuer_reports.postgres import PostgresWorkflowStore
from app.application.issuer_reports.services import IssuerReportService
from app.application.issuer_reports.supabase_storage import SupabasePrivateEvidenceStore


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"]
    service: str
    version: str
    timestamp: datetime


app = FastAPI(
    title="Tanzania Equity Intelligence API",
    version="0.1.0",
    description="Evidence-first API for Tanzanian capital-market research.",
    docs_url="/docs",
    redoc_url=None,
)

app.include_router(calculations_router)
app.include_router(extended_calculations_router)
app.include_router(issuer_reports_router)
app.include_router(market_data_router)

# Durable adapters are enabled only when explicit server-side configuration exists.
# No in-memory fallback is permitted for the HTTP workflow.
if os.getenv("TEI_DATABASE_URL") and os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SERVICE_ROLE_KEY"):
    app.state.issuer_report_service = IssuerReportService(
        PostgresWorkflowStore(), SupabasePrivateEvidenceStore()
    )
else:
    app.state.issuer_report_service = None

if os.getenv("TEI_DATABASE_URL"):
    app.state.market_data_import_store = PostgresMarketDataImportStore()
else:
    app.state.market_data_import_store = None


@app.middleware("http")
async def calculation_service_authentication(request: Request, call_next):
    """Require a server-to-server credential for calculation endpoints.

    This protects the service boundary; it is not end-user authentication or
    authorization. The web server keeps the secret server-side and forwards it
    only to this API. Health and OpenAPI documentation remain independently
    usable.
    """
    if request.url.path.startswith("/api/v1/calculations/"):
        expected = os.environ.get("TEI_API_SHARED_SECRET", "")
        if not expected:
            return JSONResponse(
                status_code=503,
                content={"detail": "Calculation API service authentication is not configured."},
            )
        supplied = request.headers.get("x-tei-api-key", "")
        if not secrets.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid or missing calculation service credential."},
            )
    return await call_next(request)


@app.get("/health", response_model=HealthResponse, tags=["operations"])
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="tei-api",
        version=app.version,
        timestamp=datetime.now(UTC),
    )
