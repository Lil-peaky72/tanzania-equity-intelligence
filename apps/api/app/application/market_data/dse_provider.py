"""Secure adapter for a licensed DSE HTTP data interface.

The adapter is disabled until an explicit server-side endpoint and credential
are configured.  It validates every provider response and never substitutes
public pages or fabricated observations.
"""
from __future__ import annotations

import hashlib
import os
import time
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from uuid import UUID

import httpx
from pydantic import ValidationError

from app.domains.market_data.models import (
    EquityDailyBar,
    MarketDataSource,
    PriceAdjustmentBasis,
)
from app.domains.market_data.providers import DailyBarBatch, DailyBarQuery


class DSEProviderConfigurationError(RuntimeError):
    pass


class DSEProviderResponseError(RuntimeError):
    pass


class DSEMarketDataProvider:
    source_code = "DSE_OFFICIAL"

    def __init__(
        self,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        source: MarketDataSource | None = None,
        timeout_seconds: float = 15,
        retries: int = 2,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = (base_url or os.getenv("TEI_DSE_API_BASE_URL", "")).rstrip("/")
        self.api_key = api_key if api_key is not None else os.getenv("TEI_DSE_API_KEY", "")
        self.source = source
        self.timeout_seconds = timeout_seconds
        self.retries = retries
        self.transport = transport
        self.last_raw_payload = None

    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key)

    def _client(self) -> httpx.Client:
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return httpx.Client(
            headers=headers,
            timeout=httpx.Timeout(self.timeout_seconds),
            transport=self.transport,
        )

    def fetch_daily_bars(self, query: DailyBarQuery) -> DailyBarBatch:
        if not self.is_configured():
            raise DSEProviderConfigurationError(
                "TEI_DSE_API_BASE_URL and TEI_DSE_API_KEY are required for live DSE ingestion."
            )
        if self.source is None:
            raise DSEProviderConfigurationError(
                "A registered DSE market-data source is required."
            )

        url = f"{self.base_url}/equity/daily-bars"
        params = {
            "instrument_code": query.instrument_code,
            "start_date": query.start_date.isoformat(),
            "end_date": query.end_date.isoformat(),
        }
        last_error: Exception | None = None
        with self._client() as client:
            for attempt in range(self.retries + 1):
                try:
                    response = client.get(url, params=params)
                    response.raise_for_status()
                    return self._parse_response(response, query)
                except DSEProviderResponseError:
                    raise
                except (httpx.HTTPError, ValidationError) as exc:
                    last_error = exc
                    if attempt < self.retries:
                        time.sleep(0.25 * (2**attempt))
                    else:
                        break
        raise DSEProviderResponseError(
            f"Live DSE daily-bars request failed after {self.retries + 1} attempts."
        ) from last_error

    def _parse_response(
        self,
        response: httpx.Response,
        query: DailyBarQuery,
    ) -> DailyBarBatch:
        try:
            payload = response.json()
        except ValueError as exc:
            raise DSEProviderResponseError("DSE provider returned non-JSON content.") from exc

        if isinstance(payload, list):
            records_payload = payload
        elif isinstance(payload, dict):
            records_payload = (
                payload.get("records")
                or payload.get("data")
                or payload.get("results")
                or payload.get("items")
                or []
            )
        else:
            records_payload = []
        if not isinstance(records_payload, list):
            raise DSEProviderResponseError("DSE provider records must be a JSON array.")
        self.last_raw_payload = payload

        fetched_at = datetime.now(timezone.utc)
        raw = response.content
        request_reference = "dse-http-" + hashlib.sha256(
            raw[:1024] + str(fetched_at.timestamp()).encode("ascii")
        ).hexdigest()

        records: list[EquityDailyBar] = []
        for item in records_payload:
            if not isinstance(item, dict):
                raise DSEProviderResponseError("DSE provider record must be a JSON object.")
            try:
                trade_date = date.fromisoformat(str(
                    item.get("trade_date") or item.get("tradeDate") or item.get("date")
                ))
                instrument_code = str(
                    item.get("instrument_code")
                    or item.get("instrumentCode")
                    or item.get("symbol")
                    or query.instrument_code
                ).strip().upper()
                bar = EquityDailyBar(
                    instrument_code=instrument_code,
                    trade_date=trade_date,
                    open_price=self._decimal(item, ("open_price", "openPrice", "open")),
                    high_price=self._decimal(item, ("high_price", "highPrice", "high")),
                    low_price=self._decimal(item, ("low_price", "lowPrice", "low")),
                    close_price=self._decimal(
                        item,
                        ("close_price", "closePrice", "close", "last_price", "lastPrice"),
                    ),
                    volume=self._decimal(item, ("volume", "traded_volume", "tradedVolume"), default=Decimal("0")),
                    turnover=self._decimal(item, ("turnover", "value", "traded_value"), default=Decimal("0")),
                    deal_count=int(
                        item.get("deal_count")
                        or item.get("dealCount")
                        or item.get("deals")
                        or 0
                    ),
                    currency_code=str(item.get("currency_code", item.get("currency", "TZS"))).strip().upper(),
                    source_id=self.source.id,
                    source_record_reference=str(
                        item.get("source_record_reference")
                        or item.get("sourceRecordReference")
                        or item.get("id")
                        or f"dse-http/{trade_date.isoformat()}/{instrument_code}"
                    )[:300],
                    source_published_at=self._aware_datetime(
                        item.get("published_at") or item.get("publishedAt")
                    ),
                    captured_at=fetched_at,
                    adjustment_basis=PriceAdjustmentBasis.REPORTED_UNADJUSTED,
                )
            except (InvalidOperation, KeyError, TypeError, ValueError, ValidationError) as exc:
                raise DSEProviderResponseError(
                    "DSE provider returned a record that failed normalized validation."
                ) from exc
            records.append(bar)

        return DailyBarBatch(
            source_code=self.source_code,
            fetched_at=fetched_at,
            request_reference=request_reference,
            records=tuple(records),
        )

    @staticmethod
    def _decimal(
        item: dict,
        names: tuple[str, ...],
        *,
        default: Decimal | None = None,
    ) -> Decimal:
        for name in names:
            if name in item and item[name] is not None:
                value = Decimal(str(item[name]).replace(",", "").strip())
                if not value.is_finite() or value < 0:
                    raise ValueError("provider numeric value must be finite and non-negative")
                return value
        if default is not None:
            return default
        raise KeyError(names[0])

    @staticmethod
    def _aware_datetime(value) -> datetime | None:
        if value in (None, ""):
            return None
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("provider published_at must include a timezone")
        return parsed
