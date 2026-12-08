"""Privileged CSV intake for source-registered market observations."""
from datetime import UTC, datetime
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.application.issuer_reports.context import ActorContext, Role
from app.application.market_data.csv_import import (
    DuplicateMarketDataImport, MarketSeriesType, import_dse_csv,
)
from app.application.market_data.postgres import PostgresMarketDataImportStore
from app.api.issuer_auth import authenticated_issuer_actor

router = APIRouter(prefix="/api/v1/market-data", tags=["market data"])
MAX_CSV_BYTES = 25 * 1024 * 1024


def get_market_store(request: Request) -> PostgresMarketDataImportStore:
    store = getattr(request.app.state, "market_data_import_store", None)
    if store is None:
        raise HTTPException(status_code=503, detail="Market-data persistence is not configured.")
    return store


@router.post("/imports/csv", status_code=status.HTTP_201_CREATED)
async def import_market_csv(
    request: Request,
    source_code: str = Query(min_length=2, max_length=40),
    series_type: MarketSeriesType = Query(),
    filename: str = Query(min_length=5, max_length=255),
    actor: ActorContext = Depends(authenticated_issuer_actor),
    store: PostgresMarketDataImportStore = Depends(get_market_store),
):
    if Role.DATA_ADMIN not in actor.roles:
        raise HTTPException(status_code=403, detail="A global data_admin role is required.")
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=422, detail="filename must end in .csv")
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type not in {"text/csv", "application/octet-stream"}:
        raise HTTPException(status_code=415, detail="Content-Type must be text/csv or application/octet-stream.")
    chunks: list[bytes] = []
    total_bytes = 0
    async for chunk in request.stream():
        total_bytes += len(chunk)
        if total_bytes > MAX_CSV_BYTES:
            raise HTTPException(status_code=413, detail="CSV exceeds the 25 MiB import limit.")
        chunks.append(chunk)
    content = b"".join(chunks)
    if not content:
        raise HTTPException(status_code=422, detail="CSV request body is empty.")
    try:
        result = import_dse_csv(
            store, source_code=source_code, series_type=series_type,
            filename=filename, content=content, imported_by=actor.actor_id,
            imported_at=datetime.now(UTC),
        )
    except DuplicateMarketDataImport as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None
    return result.model_dump(mode="json")
