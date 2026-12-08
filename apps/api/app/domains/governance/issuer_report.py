"""Issuer report intake record: the publication a set of observations comes from.

An IssuerReport identifies the reporting package (issuer, period, scope). It
holds no financial values and no mutable review state; workflow status is
derived from the evidence, extraction and review records that reference it.
Unknown statement context is represented as ``UNKNOWN``, never guessed.
"""
from datetime import date, datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import Field, field_validator, model_validator

from .models import EvidenceModel


class ReportPeriodType(StrEnum):
    ANNUAL = "annual"
    INTERIM = "interim"
    QUARTER = "quarter"


class ConsolidationScope(StrEnum):
    CONSOLIDATED = "consolidated"
    SEPARATE = "separate"
    UNKNOWN = "unknown"


class IssuerReport(EvidenceModel):
    id: UUID = Field(default_factory=uuid4)
    issuer_code: Annotated[str, Field(min_length=1, max_length=32)]
    title: Annotated[str, Field(min_length=1, max_length=300)]
    period_type: ReportPeriodType
    period_start: date
    period_end: date
    consolidation_scope: ConsolidationScope = ConsolidationScope.UNKNOWN
    reporting_currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
    registered_by: Annotated[str, Field(min_length=1, max_length=200)]
    registered_at: datetime

    @field_validator("registered_at")
    @classmethod
    def registered_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("registered_at must include a timezone")
        return value

    @model_validator(mode="after")
    def period_must_be_ordered(self) -> "IssuerReport":
        if self.period_end < self.period_start:
            raise ValueError("period_end must be on or after period_start")
        return self
