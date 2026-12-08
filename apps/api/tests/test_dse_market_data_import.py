from contextlib import nullcontext
from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from app.application.market_data.csv_import import (
    MarketSeriesType, import_dse_csv,
)
from app.domains.governance.evidence import SourceRightsStatus
from app.domains.market_data.models import MarketDataSource, MarketDataSourceType


NOW = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)


class FakeStore:
    def __init__(self, source=None):
        self.source = source or MarketDataSource(
            source_code="DSE_OFFICIAL",
            display_name="DSE synthetic test source",
            source_type=MarketDataSourceType.EXCHANGE,
            rights_status=SourceRightsStatus.UNASSESSED,
        )
        self.bars = set()
        self.levels = set()
        self.batches = []
        self.accepted_bars = []
        self.accepted_levels = []
        self.quarantine = []
    def transaction(self):
        return nullcontext()
    def source_by_code(self, code):
        return self.source if code == self.source.source_code else None
    def begin_import(self, batch):
        self.batches.append(batch)
    def contains_daily_bar(self, source_id, instrument_code, trade_date):
        return (source_id, instrument_code, trade_date) in self.bars
    def contains_index_level(self, source_id, index_code, trade_date):
        return (source_id, index_code, trade_date) in self.levels
    def add_daily_bars(self, rows, batch_id):
        self.accepted_bars.extend(rows)
        self.bars.update((r.source_id,r.instrument_code,r.trade_date) for r in rows)
    def add_index_levels(self, rows, batch_id):
        self.accepted_levels.extend(rows)
        self.levels.update((r.source_id,r.index_code,r.trade_date) for r in rows)
    def add_quarantine(self, rows, batch_id):
        self.quarantine.extend(rows)
    def complete_import(self, batch):
        pass


def test_equity_csv_import_preserves_rows_and_quarantines_bad_rows():
    store = FakeStore()
    csv = (
        "instrument_code,trade_date,open_price,high_price,low_price,close_price,volume,turnover,deal_count,currency_code,source_record_reference\n"
        "CRDB,2026-12-01,500,520,490,510,1000,510000,12,TZS,dse/row/1\n"
        "NMB,2026-12-01,400,390,380,385,100,38500,2,TZS,dse/row/2\n"
        "TBL,2026-12-01,100,110,90,105,10,1050,1,TZS,dse/row/3\n"
    ).encode()
    result = import_dse_csv(
        store, source_code="DSE_OFFICIAL", series_type=MarketSeriesType.EQUITY_DAILY_BAR,
        filename="dse-bars.csv", content=csv, imported_by="admin-1", imported_at=NOW,
    )
    assert result.batch.accepted_count == 2
    assert result.batch.quarantined_count == 1
    assert result.accepted[0].instrument_code == "CRDB"
    assert result.accepted[0].close_price == 510
    assert result.quarantined[0].row_number == 3
    assert store.source.rights_status is SourceRightsStatus.UNASSESSED


def test_duplicate_daily_rows_are_counted_not_overwritten():
    store = FakeStore()
    csv = (
        "instrument_code,trade_date,open_price,high_price,low_price,close_price,volume,turnover,deal_count,currency_code,source_record_reference\n"
        "CRDB,2026-12-01,500,520,490,510,1000,510000,12,TZS,dse/row/1\n"
        "CRDB,2026-12-01,500,520,490,510,1000,510000,12,TZS,dse/row/2\n"
    ).encode()
    result = import_dse_csv(
        store, source_code="DSE_OFFICIAL", series_type=MarketSeriesType.EQUITY_DAILY_BAR,
        filename="duplicate.csv", content=csv, imported_by="admin-1", imported_at=NOW,
    )
    assert result.batch.accepted_count == 1
    assert result.duplicates == 1


def test_existing_observation_is_not_overwritten():
    store = FakeStore()
    store.bars.add((store.source.id, "CRDB", date(2026, 12, 1)))
    csv = (
        "instrument_code,trade_date,open_price,high_price,low_price,close_price,volume,turnover,deal_count,currency_code,source_record_reference\n"
        "CRDB,2026-12-01,500,520,490,510,1000,510000,12,TZS,dse/row/1\n"
    ).encode()
    result = import_dse_csv(
        store, source_code="DSE_OFFICIAL", series_type=MarketSeriesType.EQUITY_DAILY_BAR,
        filename="existing.csv", content=csv, imported_by="admin-1", imported_at=NOW,
    )
    assert result.accepted == ()
    assert result.duplicates == 1


def test_index_level_import_has_unique_ids_and_source_lineage():
    store = FakeStore()
    csv = (
        "index_code,trade_date,close_level,currency_code,source_record_reference\n"
        "TSE,2026-12-01,2500.25,TZS,index/1\n"
        "TSE,2026-12-02,2510.50,TZS,index/2\n"
    ).encode()
    result = import_dse_csv(
        store, source_code="DSE_OFFICIAL", series_type=MarketSeriesType.INDEX_DAILY_LEVEL,
        filename="indices.csv", content=csv, imported_by="admin-1", imported_at=NOW,
    )
    assert len(result.accepted) == 2
    assert result.accepted[0].id != result.accepted[1].id
    assert result.accepted[1].close_level == 2510.50


def test_import_requires_registered_source_and_timezone():
    store = FakeStore()
    with pytest.raises(ValueError, match="not registered"):
        import_dse_csv(
            store, source_code="OTHER", series_type=MarketSeriesType.INDEX_DAILY_LEVEL,
            filename="x.csv", content=b"index_code,trade_date,close_level,currency_code,source_record_reference\n",
            imported_by="admin-1", imported_at=NOW,
        )
    with pytest.raises(ValueError, match="timezone-aware"):
        import_dse_csv(
            store, source_code="DSE_OFFICIAL", series_type=MarketSeriesType.INDEX_DAILY_LEVEL,
            filename="x.csv", content=b"index_code,trade_date,close_level,currency_code,source_record_reference\n",
            imported_by="admin-1", imported_at=datetime(2026,12,8),
        )


def test_csv_requires_explicit_schema_and_utf8():
    store = FakeStore()
    with pytest.raises(ValueError, match="missing required columns"):
        import_dse_csv(
            store, source_code="DSE_OFFICIAL", series_type=MarketSeriesType.INDEX_DAILY_LEVEL,
            filename="bad.csv", content=b"date,level\n2026-12-01,100",
            imported_by="admin-1", imported_at=NOW,
        )
    with pytest.raises(ValueError, match="UTF-8"):
        import_dse_csv(
            store, source_code="DSE_OFFICIAL", series_type=MarketSeriesType.INDEX_DAILY_LEVEL,
            filename="bad.csv", content=b"\xff",
            imported_by="admin-1", imported_at=NOW,
        )
