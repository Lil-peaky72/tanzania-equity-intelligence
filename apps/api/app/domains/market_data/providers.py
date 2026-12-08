"""Provider-neutral market-data contracts inspired by OpenBB's extension model.

This module defines integration boundaries only. It ships no provider, makes no
network requests, and never falls back to another source automatically.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .models import EquityDailyBar, MarketDataSource
from .validation import validate_bar_for_analytics, validate_source_for_analytics


class DailyBarQuery(BaseModel):
    """A bounded request for source-reported daily bars."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    instrument_code: str = Field(min_length=1, max_length=32)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def validate_date_range(self) -> "DailyBarQuery":
        if self.end_date < self.start_date:
            raise ValueError("end_date must not precede start_date")
        return self


class DailyBarBatch(BaseModel):
    """A provider response with request-level provenance."""

    model_config = ConfigDict(frozen=True, extra="forbid", arbitrary_types_allowed=True)

    source_code: str = Field(pattern=r"^[A-Z][A-Z0-9_.-]{1,39}$")
    fetched_at: datetime
    request_reference: str = Field(min_length=1, max_length=300)
    records: tuple[EquityDailyBar, ...]

    @field_validator("fetched_at")
    @classmethod
    def fetched_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("fetched_at must include a timezone")
        return value


@runtime_checkable
class MarketDataProvider(Protocol):
    """Minimal adapter contract; each adapter represents exactly one source."""

    @property
    def source_code(self) -> str:
        """Stable code matching a registered MarketDataSource."""

    def fetch_daily_bars(self, query: DailyBarQuery) -> DailyBarBatch:
        """Return source-reported records without silently changing providers."""


class MarketDataProviderNotFound(LookupError):
    """Raised when no explicitly registered provider exists for a source."""


class MarketDataProviderRegistry:
    """Explicit source-to-provider registry with no implicit fallback."""

    def __init__(self) -> None:
        self._providers: dict[str, MarketDataProvider] = {}

    def register(self, provider: MarketDataProvider) -> None:
        code = provider.source_code
        if not code or code.strip() != code:
            raise ValueError("provider source_code must be a non-empty stable code")
        if code in self._providers:
            raise ValueError(f"provider already registered for source: {code}")
        self._providers[code] = provider

    def get(self, source_code: str) -> MarketDataProvider:
        try:
            return self._providers[source_code]
        except KeyError as exc:
            raise MarketDataProviderNotFound(
                f"No provider is registered for source: {source_code}"
            ) from exc

    @property
    def source_codes(self) -> tuple[str, ...]:
        return tuple(sorted(self._providers))


def fetch_authorized_daily_bars(
    registry: MarketDataProviderRegistry,
    query: DailyBarQuery,
    source: MarketDataSource,
    *,
    use_case: str,
) -> DailyBarBatch:
    """Fetch from one named provider and enforce source rights/provenance.

    Rights are checked before contacting the provider. Provider selection is
    explicit; failures propagate and never trigger another-source fallback.
    """
    validate_source_for_analytics(source, use_case=use_case)
    provider = registry.get(source.source_code)
    batch = provider.fetch_daily_bars(query)

    if batch.source_code != source.source_code:
        raise ValueError("provider response source_code does not match registered source")

    seen_trade_dates: set[date] = set()
    for bar in batch.records:
        if bar.instrument_code != query.instrument_code:
            raise ValueError("provider returned a different instrument than requested")
        if not query.start_date <= bar.trade_date <= query.end_date:
            raise ValueError("provider returned a record outside the requested date range")
        if bar.source_id != source.id:
            raise ValueError("provider returned a record linked to a different source")
        if bar.trade_date in seen_trade_dates:
            raise ValueError(
                "provider returned duplicate daily bars for the same instrument and trade date"
            )
        seen_trade_dates.add(bar.trade_date)
        validate_bar_for_analytics(bar, source, use_case=use_case)

    return batch
