"""PostgreSQL persistence for append-only market-data CSV captures."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date
import os
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.domains.governance.evidence import SourceRightsStatus
from app.domains.market_data.models import MarketDataSource, MarketDataSourceType
from .csv_import import (
    EquityMarketCapSnapshot, IndexDailyLevel, MarketDailySummary,
    DuplicateMarketDataImport, MarketDataImportBatch, QuarantinedRow,
)


class PostgresMarketDataImportStore:
    def __init__(self, database_url: str | None = None) -> None:
        self._database_url = database_url or os.getenv("TEI_DATABASE_URL")
        if not self._database_url:
            raise RuntimeError("TEI_DATABASE_URL is required for market-data persistence.")
        self._connection: ContextVar[psycopg.Connection | None] = ContextVar(
            f"tei_market_data_connection_{id(self)}", default=None
        )

    @contextmanager
    def transaction(self):
        if self._connection.get() is not None:
            raise RuntimeError("Nested market-data transactions are not supported.")
        with psycopg.connect(self._database_url, row_factory=dict_row) as conn:
            token = self._connection.set(conn)
            try:
                with conn.transaction():
                    yield
            finally:
                self._connection.reset(token)

    def _execute(self, sql: str, params=(), *, returning=False):
        active = self._connection.get()
        if active is not None:
            cursor = active.execute(sql, params)
            return cursor.fetchone() if returning else None
        with psycopg.connect(self._database_url, row_factory=dict_row) as conn:
            cursor = conn.execute(sql, params)
            return cursor.fetchone() if returning else None

    def source_by_code(self, source_code: str) -> MarketDataSource | None:
        row = self._execute(
            """select id,source_code,display_name,source_type,rights_status,
                      terms_version,terms_url,rights_reviewed_at,permitted_uses,
                      rights_review_notes
               from public.tei_market_data_sources where source_code=%s""",
            (source_code,), returning=True,
        )
        if row is None:
            return None
        return MarketDataSource.model_validate({
            **row,
            "source_type": MarketDataSourceType(row["source_type"]),
            "rights_status": SourceRightsStatus(row["rights_status"]),
        })

    def begin_import(self, batch: MarketDataImportBatch) -> None:
        # Serialize all imports from this source before checking file/row duplicates.
        locked = self._execute(
            "select id from public.tei_market_data_sources where id=%s for update",
            (batch.source_id,), returning=True,
        )
        if locked is None:
            raise LookupError("Registered market-data source disappeared before import.")
        self._execute(
            """insert into public.tei_market_data_import_batches
               (id,source_id,series_type,filename,content_sha256,imported_by,
                imported_at,accepted_count,quarantined_count,duplicate_count,status)
               values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               on conflict (source_id,content_sha256) do nothing""",
            (batch.id,batch.source_id,batch.series_type.value,batch.filename,
             batch.content_sha256,batch.imported_by,batch.imported_at,
             batch.accepted_count,batch.quarantined_count,batch.duplicate_count,batch.status),
        )
        row = self._execute(
            "select id from public.tei_market_data_import_batches where source_id=%s and content_sha256=%s",
            (batch.source_id,batch.content_sha256), returning=True,
        )
        if row is None or row["id"] != batch.id:
            raise DuplicateMarketDataImport("This exact source file has already been imported.")

    def contains_daily_bar(self, source_id: UUID, instrument_code: str, trade_date: date) -> bool:
        row = self._execute(
            "select 1 from public.tei_equity_daily_bars where source_id=%s and instrument_code=%s and trade_date=%s",
            (source_id,instrument_code,trade_date), returning=True,
        )
        return row is not None

    def contains_index_level(self, source_id: UUID, index_code: str, trade_date: date) -> bool:
        row = self._execute(
            "select 1 from public.tei_index_daily_levels where source_id=%s and index_code=%s and trade_date=%s",
            (source_id,index_code,trade_date), returning=True,
        )
        return row is not None

    def contains_market_cap(self, source_id: UUID, instrument_code: str, trade_date: date) -> bool:
        row = self._execute(
            "select 1 from public.tei_equity_market_cap_snapshots where source_id=%s and instrument_code=%s and trade_date=%s",
            (source_id,instrument_code,trade_date), returning=True,
        )
        return row is not None

    def contains_market_summary(self, source_id: UUID, trade_date: date) -> bool:
        row = self._execute(
            "select 1 from public.tei_market_daily_summaries where source_id=%s and trade_date=%s",
            (source_id,trade_date), returning=True,
        )
        return row is not None

    def add_market_caps(self, rows: tuple[EquityMarketCapSnapshot, ...], batch_id: UUID) -> None:
        for row in rows:
            self._execute(
                """insert into public.tei_equity_market_cap_snapshots
                   (id,batch_id,source_id,instrument_code,trade_date,market_cap,
                    currency_code,source_record_reference,captured_at)
                   values (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (row.id,batch_id,row.source_id,row.instrument_code,row.trade_date,
                 row.market_cap,row.currency_code,row.source_record_reference,row.captured_at),
            )

    def add_market_summaries(self, rows: tuple[MarketDailySummary, ...], batch_id: UUID) -> None:
        for row in rows:
            self._execute(
                """insert into public.tei_market_daily_summaries
                   (id,batch_id,source_id,trade_date,total_market_cap,domestic_market_cap,
                    equity_turnover,equity_volume,equity_deal_count,currency_code,
                    source_record_reference,captured_at)
                   values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (row.id,batch_id,row.source_id,row.trade_date,row.total_market_cap,
                 row.domestic_market_cap,row.equity_turnover,row.equity_volume,
                 row.equity_deal_count,row.currency_code,row.source_record_reference,row.captured_at),
            )

    def add_daily_bars(self, rows, batch_id: UUID) -> None:
        for row in rows:
            self._execute(
                """insert into public.tei_equity_daily_bars
                   (id,batch_id,source_id,instrument_code,trade_date,open_price,
                    high_price,low_price,close_price,volume,turnover,deal_count,
                    currency_code,source_record_reference,captured_at,
                    adjustment_basis,adjustment_method)
                   values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (row.id,batch_id,row.source_id,row.instrument_code,row.trade_date,
                 row.open_price,row.high_price,row.low_price,row.close_price,row.volume,
                 row.turnover,row.deal_count,row.currency_code,row.source_record_reference,
                 row.captured_at,row.adjustment_basis.value,row.adjustment_method),
            )

    def add_index_levels(self, rows: tuple[IndexDailyLevel, ...], batch_id: UUID) -> None:
        for row in rows:
            self._execute(
                """insert into public.tei_index_daily_levels
                   (id,batch_id,source_id,index_code,trade_date,close_level,
                    currency_code,source_record_reference,captured_at)
                   values (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (row.id,batch_id,row.source_id,row.index_code,row.trade_date,
                 row.close_level,row.currency_code,row.source_record_reference,row.captured_at),
            )

    def add_quarantine(self, rows: tuple[QuarantinedRow, ...], batch_id: UUID) -> None:
        for row in rows:
            self._execute(
                """insert into public.tei_market_data_quarantine
                   (batch_id,row_number,raw_record,errors) values (%s,%s,%s,%s)""",
                (batch_id,row.row_number,Jsonb(row.raw_record),Jsonb(list(row.errors))),
            )

    def complete_import(self, batch: MarketDataImportBatch) -> None:
        self._execute(
            """update public.tei_market_data_import_batches
               set accepted_count=%s,quarantined_count=%s,duplicate_count=%s,status=%s
               where id=%s""",
            (batch.accepted_count,batch.quarantined_count,batch.duplicate_count,
             batch.status,batch.id),
        )


    def _fetchall(self, sql: str, params=()):
        active = self._connection.get()
        if active is not None:
            return active.execute(sql, params).fetchall()
        with psycopg.connect(self._database_url, row_factory=dict_row) as conn:
            return conn.execute(sql, params).fetchall()

    def list_sources(self):
        rows = self._fetchall(
            """select source_code,display_name,source_type,rights_status,
                      terms_version,terms_url,rights_reviewed_at,permitted_uses,
                      rights_review_notes
               from public.tei_market_data_sources order by source_code"""
        )
        return [dict(row) for row in rows]

    def list_coverage(self):
        rows = self._fetchall(
            """select source_code,series_type,series_code,observation_count,
                      first_trade_date,last_trade_date,latest_capture_at,
                      rights_status,analytics_eligible
               from public.tei_market_data_coverage
               order by series_type,series_code,source_code"""
        )
        return [dict(row) for row in rows]

    def list_analytics_daily_bars(self, instrument_code: str, start_date: date,
                                  end_date: date, limit: int):
        rows = self._fetchall(
            """select b.instrument_code,b.trade_date,b.open_price,b.high_price,
                      b.low_price,b.close_price,b.volume,b.turnover,b.deal_count,
                      b.currency_code,s.source_code,b.source_record_reference,
                      b.captured_at,b.adjustment_basis,b.adjustment_method
               from public.tei_analytics_equity_daily_bars b
               join public.tei_market_data_sources s on s.id=b.source_id
               where b.instrument_code=%s and b.trade_date between %s and %s
               order by b.trade_date asc limit %s""",
            (instrument_code,start_date,end_date,limit),
        )
        return [dict(row) for row in rows]

    def list_analytics_index_levels(self, index_code: str, start_date: date,
                                    end_date: date, limit: int):
        rows = self._fetchall(
            """select d.index_code,d.trade_date,d.close_level,d.currency_code,
                      s.source_code,d.source_record_reference,d.captured_at
               from public.tei_analytics_index_daily_levels d
               join public.tei_market_data_sources s on s.id=d.source_id
               where d.index_code=%s and d.trade_date between %s and %s
               order by d.trade_date asc limit %s""",
            (index_code,start_date,end_date,limit),
        )
        return [dict(row) for row in rows]
