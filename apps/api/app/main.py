from datetime import UTC, datetime
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict

from app.api.calculations import router as calculations_router
from app.api.extended_calculations import router as extended_calculations_router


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


@app.get("/health", response_model=HealthResponse, tags=["operations"])
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="tei-api",
        version=app.version,
        timestamp=datetime.now(UTC),
    )
