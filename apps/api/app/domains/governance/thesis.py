from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

from .models import EvidenceModel


class ThesisStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    UNDER_REVIEW = "under_review"
    INVALIDATED = "invalidated"
    CLOSED = "closed"


class EvidenceClassification(StrEnum):
    SUPPORTING = "supporting"
    CONTRADICTING = "contradicting"
    NEUTRAL = "neutral"


class EvidenceReliability(StrEnum):
    UNVERIFIED = "unverified"
    CORROBORATED = "corroborated"
    VERIFIED = "verified"
    DISPUTED = "disputed"


class PredictionDirection(StrEnum):
    ABOVE = "above"
    BELOW = "below"
    EQUALS = "equals"
    INCREASES = "increases"
    DECREASES = "decreases"


class PredictionOutcome(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PARTIALLY_CONFIRMED = "partially_confirmed"
    REJECTED = "rejected"
    UNRESOLVED = "unresolved"


class ThesisDecisionType(StrEnum):
    MAINTAIN = "maintain"
    STRENGTHEN = "strengthen"
    WEAKEN = "weaken"
    INVALIDATE = "invalidate"
    CLOSE = "close"


class TimestampedModel(EvidenceModel):
    @field_validator("*")
    @classmethod
    def no_timezone_naive_fields(cls, value: object) -> object:
        if isinstance(value, datetime) and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Timestamp fields must include a timezone")
        return value


class ResearchThesis(TimestampedModel):
    id: UUID = Field(default_factory=uuid4)
    company_id: Annotated[str, Field(min_length=1, max_length=100)]
    instrument: Annotated[str, Field(min_length=1, max_length=100)]
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
    title: Annotated[str, Field(min_length=3, max_length=200)]
    bull_case: Annotated[str, Field(min_length=1, max_length=5000)]
    bear_case: Annotated[str, Field(min_length=1, max_length=5000)]
    rationale: Annotated[str, Field(min_length=1, max_length=5000)]
    horizon: Annotated[str, Field(min_length=2, max_length=100)]
    key_assumptions: tuple[Annotated[str, Field(min_length=1, max_length=1000)], ...]
    risks_and_catalysts: tuple[Annotated[str, Field(min_length=1, max_length=1000)], ...]
    status: ThesisStatus = ThesisStatus.DRAFT
    author_id: Annotated[str, Field(min_length=1, max_length=200)]
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="after")
    def validate_timestamps(self) -> "ResearchThesis":
        if self.updated_at < self.created_at:
            raise ValueError("updated_at cannot precede created_at")
        return self


class ThesisRevision(TimestampedModel):
    id: UUID = Field(default_factory=uuid4)
    thesis_id: UUID
    revision_number: Annotated[int, Field(ge=1)]
    author_id: Annotated[str, Field(min_length=1, max_length=200)]
    changed_at: datetime
    change_summary: Annotated[str, Field(min_length=1, max_length=2000)]
    thesis_snapshot: ResearchThesis


class ThesisEvidence(TimestampedModel):
    id: UUID = Field(default_factory=uuid4)
    thesis_id: UUID
    description: Annotated[str, Field(min_length=3, max_length=5000)]
    source_name: Annotated[str, Field(min_length=2, max_length=300)]
    source_url: HttpUrl | None = None
    source_reference: Annotated[str | None, Field(max_length=500)] = None
    publication_date: date | None = None
    retrieved_at: datetime | None = None
    observation_date: date | None = None
    classification: EvidenceClassification
    reliability: EvidenceReliability = EvidenceReliability.UNVERIFIED
    metric_reference: Annotated[str | None, Field(max_length=300)] = None
    analyst_commentary: Annotated[str, Field(min_length=1, max_length=3000)]
    added_by: Annotated[str, Field(min_length=1, max_length=200)]
    added_at: datetime

    @model_validator(mode="after")
    def validate_source_and_dates(self) -> "ThesisEvidence":
        if self.source_url is None and not self.source_reference:
            raise ValueError("Evidence requires a source URL or document/reference locator")
        if self.publication_date and self.retrieved_at:
            if self.publication_date > self.retrieved_at.date():
                raise ValueError("Publication date cannot be later than retrieval date")
        if self.retrieved_at is not None and (
            self.retrieved_at.tzinfo is None or self.retrieved_at.utcoffset() is None
        ):
            raise ValueError("retrieved_at must include a timezone")
        return self


class ResearchPrediction(TimestampedModel):
    id: UUID = Field(default_factory=uuid4)
    thesis_id: UUID
    statement: Annotated[str, Field(min_length=3, max_length=3000)]
    metric: Annotated[str, Field(min_length=1, max_length=200)]
    unit: Annotated[str, Field(min_length=1, max_length=50)]
    currency: Annotated[str | None, Field(pattern=r"^[A-Z]{3}$")] = None
    baseline_value: Decimal | None = None
    target_value: Decimal
    direction: PredictionDirection
    evaluation_date: date
    evidence_ids: tuple[UUID, ...] = ()
    author_id: Annotated[str, Field(min_length=1, max_length=200)]
    registered_at: datetime
    outcome: PredictionOutcome = PredictionOutcome.PENDING
    outcome_value: Decimal | None = None
    outcome_evaluated_at: datetime | None = None
    outcome_commentary: Annotated[str | None, Field(max_length=3000)] = None

    @model_validator(mode="after")
    def validate_prediction(self) -> "ResearchPrediction":
        if not self.target_value.is_finite():
            raise ValueError("target_value must be finite")
        if self.baseline_value is not None and not self.baseline_value.is_finite():
            raise ValueError("baseline_value must be finite")
        if self.outcome_value is not None and not self.outcome_value.is_finite():
            raise ValueError("outcome_value must be finite")
        if self.outcome is not PredictionOutcome.PENDING:
            if self.outcome_evaluated_at is None:
                raise ValueError("Evaluated predictions require outcome_evaluated_at")
            if self.outcome_value is None:
                raise ValueError("Evaluated predictions require outcome_value")
        if self.outcome is PredictionOutcome.PENDING and (
            self.outcome_value is not None or self.outcome_evaluated_at is not None
        ):
            raise ValueError("Pending predictions cannot contain outcome results")
        return self


class PredictionRevision(TimestampedModel):
    id: UUID = Field(default_factory=uuid4)
    prediction_id: UUID
    revision_number: Annotated[int, Field(ge=1)]
    author_id: Annotated[str, Field(min_length=1, max_length=200)]
    changed_at: datetime
    reason: Annotated[str, Field(min_length=1, max_length=2000)]
    replacement_prediction: ResearchPrediction


class ThesisDecision(TimestampedModel):
    id: UUID = Field(default_factory=uuid4)
    thesis_id: UUID
    decision: ThesisDecisionType
    decided_at: datetime
    explanation: Annotated[str, Field(min_length=1, max_length=3000)]
    evidence_ids: tuple[UUID, ...]
    actor_id: Annotated[str, Field(min_length=1, max_length=200)]


class LedgerPermissionError(ValueError):
    pass
