"""Deterministic CSV intake for exchange daily market observations.

Imports preserve source-reported values and provenance. Invalid rows are
quarantined; no synthetic values, adjustments, or provider fallback occur.
"""
from __future__ import annotations

import csv
import hashlib
import io
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Protocol
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.domains.market_data.models import EquityDailyBar, MarketDataSource


class MarketSeriesType(StrEnum):
    EQUITY_DAILY_BAR = "equity_daily_bar"
    INDEX_DAILY_LEVEL = "index_daily_level"


class IndexDailyLevel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    index_code: str = Field(min_length=1, max_length=32)
    trade_date: date
    close_level: Decimal
    currency_code: str = Field(pattern=r"^[A-Z]{3}$")
    source_id: UUID
    source_record_reference: str = Field(min_length=1, max_length=300)
    captured_at: datetime

    @field_validator("close_level")
    @classmethod
    def validate_level(cls, value):
        if not value.is_finite() or value < 0:
            raise ValueError("index level must be finite and non-negative")
        return value

    @field_validator("captured_at")
    @classmethod
    def aware_capture_time(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("captured_at must include a timezone")
        return value


class QuarantinedRow(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    row_number: int = Field(ge=2)
    raw_record: dict[str, str]
    errors: tuple[str, ...]


class MarketDataImportBatch(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    id: UUID = Field(default_factory=uuid4)
    source_id: UUID
    series_type: MarketSeriesType
    filename: str = Field(min_length=1, max_length=255)
    content_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    imported_by: str = Field(min_length=1, max_length=200)
    imported_at: datetime
    accepted_count: int = Field(ge=0)
    quarantined_count: int = Field(ge=0)
    duplicate_count: int = Field(ge=0)
    status: str


class MarketDataImportResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    batch: MarketDataImportBatch
    accepted: tuple[EquityDailyBar | IndexDailyLevel, ...]
    quarantined: tuple[QuarantinedRow, ...]
    duplicates: int


class MarketDataImportStore(Protocol):
    def source_by_code(self, source_code: str) -> MarketDataSource | None: ...
    def begin_import(self, batch: MarketDataImportBatch) -> None: ...
    def contains_daily_bar(self, source_id: UUID, instrument_code: str, trade_date: date) -> bool: ...
    def contains_index_level(self, source_id: UUID, index_code: str, trade_date: date) -> bool: ...
    def add_daily_bars(self, rows: tuple[EquityDailyBar, ...], batch_id: UUID) -> None: ...
    def add_index_levels(self, rows: tuple[IndexDailyLevel, ...], batch_id: UUID) -> None: ...
    def add_quarantine(self, rows: tuple[QuarantinedRow, ...], batch_id: UUID) -> None: ...
    def complete_import(self, batch: MarketDataImportBatch) -> None: ...


EQUITY_COLUMNS = {
    "instrument_code", "trade_date", "open_price", "high_price", "low_price",
    "close_price", "volume", "turnover", "deal_count", "currency_code",
    "source_record_reference",
}
INDEX_COLUMNS = {
    "index_code", "trade_date", "close_level", "currency_code",
    "source_record_reference",
}


def _decimal(raw: str) -> Decimal:
    value = Decimal(raw.strip())
    if not value.is_finite() or value < 0:
        raise ValueError("must be a finite non-negative decimal")
    return value


def _parse_rows(content: bytes) -> tuple[list[dict[str, str]], tuple[str, ...]]:
    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV must be UTF-8 encoded.") from exc
    reader = csv.DictReader(io.StringIO(decoded))
    if not reader.fieldnames:
        raise ValueError("CSV must include a header row.")
    if len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError("CSV contains duplicate column names.")
    return list(reader), tuple(reader.fieldnames)


def import_dse_csv(
    store: MarketDataImportStore,
    *,
    source_code: str,
    series_type: MarketSeriesType,
    filename: str,
    content: bytes,
    imported_by: str,
    imported_at: datetime,
) -> MarketDataImportResult:
    """Capture a CSV against one pre-registered source, without granting rights."""
    if imported_at.tzinfo is None or imported_at.utcoffset() is None:
        raise ValueError("imported_at must be timezone-aware")
    if not filename.lower().endswith(".csv"):
        raise ValueError("Only CSV imports are supported.")
    source = store.source_by_code(source_code)
    if source is None:
        raise ValueError(f"Market-data source is not registered: {source_code}")
    records, headers = _parse_rows(content)
    required = EQUITY_COLUMNS if series_type is MarketSeriesType.EQUITY_DAILY_BAR else INDEX_COLUMNS
    # Header validation is exact enough to prevent silently assuming missing fields.
    header = set(headers)
    if not required.issubset(header):
        raise ValueError(f"CSV is missing required columns: {', '.join(sorted(required-header))}")
    digest = hashlib.sha256(content).hexdigest()
    batch_id = uuid4()
    accepted: list[EquityDailyBar | IndexDailyLevel] = []
    quarantined: list[QuarantinedRow] = []
    duplicates = 0
    seen: set[tuple[str, date]] = set()
    for row_number, raw in enumerate(records, start=2):
        try:
            trade_date = date.fromisoformat(raw["trade_date"].strip())
            key_code = raw["instrument_code"].strip() if series_type is MarketSeriesType.EQUITY_DAILY_BAR else raw["index_code"].strip()
            key = (key_code, trade_date)
            if not key_code:
                raise ValueError("instrument/index code is required")
            if key in seen:
                duplicates += 1
                continue
            if key in seen:
                duplicates += 1
                continue
            if series_type is MarketSeriesType.EQUITY_DAILY_BAR:
                row = EquityDailyBar(
                    instrument_code=key_code, trade_date=trade_date,
                    open_price=_decimal(raw["open_price"]), high_price=_decimal(raw["high_price"]),
                    low_price=_decimal(raw["low_price"]), close_price=_decimal(raw["close_price"]),
                    volume=_decimal(raw["volume"]), turnover=_decimal(raw["turnover"]),
                    deal_count=int(raw["deal_count"]), currency_code=raw["currency_code"].strip().upper(),
                    source_id=source.id, source_record_reference=raw["source_record_reference"].strip(),
                    captured_at=imported_at,
                )
                if store.contains_daily_bar(source.id, key_code, trade_date):
                    duplicates += 1
                    continue
            else:
                row = IndexDailyLevel(
                    index_code=key_code, trade_date=trade_date,
                    close_level=_decimal(raw["close_level"]),
                    currency_code=raw["currency_code"].strip().upper(),
                    source_id=source.id, source_record_reference=raw["source_record_reference"].strip(),
                    captured_at=imported_at,
                )
                if store.contains_index_level(source.id, key_code, trade_date):
                    duplicates += 1
                    continue
            accepted.append(row)
            seen.add(key)
        except (ValueError, InvalidOperation, ValidationError, KeyError) as exc:
            details = tuple(
                f"{'.'.join(str(part) for part in error.get('loc', ()))}: {error.get('msg')}"
                for error in exc.errors()
            ) if isinstance(exc, ValidationError) else (str(exc),)
            quarantined.append(QuarantinedRow(
                row_number=row_number, raw_record={k: str(v or "") for k, v in raw.items()},
                errors=details,
            ))
    batch = MarketDataImportBatch(
        id=batch_id, source_id=source.id, series_type=series_type, filename=filename,
        content_sha256=digest, imported_by=imported_by, imported_at=imported_at,
        accepted_count=len(accepted), quarantined_count=len(quarantined),
        duplicate_count=duplicates, status="completed",
    )
    # One database transaction makes the batch, accepted rows and quarantine atomic.
    with store.transaction():
        store.begin_import(batch)
        if series_type is MarketSeriesType.EQUITY_DAILY_BAR:
            store.add_daily_bars(tuple(accepted), batch_id)
        else:
            store.add_index_levels(tuple(accepted), batch_id)
        store.add_quarantine(tuple(quarantined), batch_id)
        store.complete_import(batch)
    return MarketDataImportResult(
        batch=batch, accepted=tuple(accepted), quarantined=tuple(quarantined),
        duplicates=duplicates,
    )
