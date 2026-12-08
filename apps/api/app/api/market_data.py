"""Privileged CSV intake for source-registered market observations."""
from datetime import UTC, date, datetime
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



def _require_market_reader(actor: ActorContext) -> None:
    allowed = {Role.READER, Role.ANALYST, Role.VALIDATOR, Role.REVIEWER, Role.DATA_ADMIN}
    if not (actor.roles & allowed):
        raise HTTPException(status_code=403, detail="A global market-data reader role is required.")


@router.get("/sources")
def list_market_sources(
    actor: ActorContext = Depends(authenticated_issuer_actor),
    store: PostgresMarketDataImportStore = Depends(get_market_store),
):
    _require_market_reader(actor)
    return {"sources": store.list_sources()}


@router.get("/coverage")
def get_market_data_coverage(
    actor: ActorContext = Depends(authenticated_issuer_actor),
    store: PostgresMarketDataImportStore = Depends(get_market_store),
):
    _require_market_reader(actor)
    return {
        "coverage": store.list_coverage(),
        "analytics_rule": "Only sources with rights_status=permitted and permitted_uses containing analytics may supply analytics observations.",
    }


@router.get("/equity-daily-bars")
def get_equity_daily_bars(
    instrument_code: str = Query(min_length=1, max_length=32),
    start_date: date = Query(),
    end_date: date = Query(),
    limit: int = Query(default=500, ge=1, le=2000),
    actor: ActorContext = Depends(authenticated_issuer_actor),
    store: PostgresMarketDataImportStore = Depends(get_market_store),
):
    _require_market_reader(actor)
    if end_date < start_date:
        raise HTTPException(status_code=422, detail="end_date must not precede start_date.")
    records = store.list_analytics_daily_bars(instrument_code, start_date, end_date, limit)
    return {
        "instrument_code": instrument_code,
        "start_date": start_date,
        "end_date": end_date,
        "records": records,
        "count": len(records),
        "rights_filter": "permitted analytics sources only",
    }


@router.get("/index-daily-levels")
def get_index_daily_levels(
    index_code: str = Query(min_length=1, max_length=32),
    start_date: date = Query(),
    end_date: date = Query(),
    limit: int = Query(default=500, ge=1, le=2000),
    actor: ActorContext = Depends(authenticated_issuer_actor),
    store: PostgresMarketDataImportStore = Depends(get_market_store),
):
    _require_market_reader(actor)
    if end_date < start_date:
        raise HTTPException(status_code=422, detail="end_date must not precede start_date.")
    records = store.list_analytics_index_levels(index_code, start_date, end_date, limit)
    return {
        "index_code": index_code,
        "start_date": start_date,
        "end_date": end_date,
        "records": records,
        "count": len(records),
        "rights_filter": "permitted analytics sources only",
    }
