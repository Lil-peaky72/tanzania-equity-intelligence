"""Issuer restatements and point-in-time observation selection.

Issuer restatements are source-published changes to previously reported facts.
They are deliberately separate from analyst-authored ObservationRevision
corrections. Selection is deterministic and never mutates the original
ObservationCandidate.
"""
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import Field, field_validator, model_validator

from .models import EvidenceModel, ObservationCandidate, SourceReference


class IssuerRestatement(EvidenceModel):
    """A source-supported, independently approved issuer restatement."""

    id: UUID = Field(default_factory=uuid4)
    candidate_id: UUID
    restatement_number: Annotated[int, Field(gt=0)]
    value: Decimal | None
    missing_reason: Annotated[str | None, Field(max_length=500)] = None
    source: SourceReference
    published_at: date
    approved_at: datetime
    approved_by: Annotated[str, Field(min_length=1, max_length=200)]
    reason: Annotated[str, Field(min_length=1, max_length=1000)]
    supersedes_restatement_id: UUID | None = None

    @field_validator("approved_at")
    @classmethod
    def approval_timestamp_must_be_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("approved_at must include a timezone")
        return value

    @field_validator("value")
    @classmethod
    def restated_value_must_be_finite(cls, value: Decimal | None) -> Decimal | None:
        if value is not None and not value.is_finite():
            raise ValueError("Restated value must be finite")
        return value

    @model_validator(mode="after")
    def validate_restatement(self) -> "IssuerRestatement":
        if self.value is None and not self.missing_reason:
            raise ValueError("missing_reason is required when value is absent")
        if self.value is not None and self.missing_reason is not None:
            raise ValueError("missing_reason must be absent when a value is supplied")
        if self.source.publication_date is not None and self.source.publication_date != self.published_at:
            raise ValueError("published_at must match the restatement source publication date")
        if self.approved_at.date() < self.published_at:
            raise ValueError("A restatement cannot be approved before it is published")
        if self.restatement_number == 1 and self.supersedes_restatement_id is not None:
            raise ValueError("The first restatement cannot supersede another restatement")
        if self.restatement_number > 1 and self.supersedes_restatement_id is None:
            raise ValueError("Subsequent restatements must identify the prior restatement")
        if self.supersedes_restatement_id == self.id:
            raise ValueError("A restatement cannot supersede itself")
        return self


class ObservationAsOfSnapshot(EvidenceModel):
    """The approved observation version knowable on a specified date."""

    candidate_id: UUID
    as_of_date: date
    value: Decimal | None
    missing_reason: str | None = None
    version_kind: str
    source_reference: SourceReference
    source_published_at: date
    approved_at: datetime
    restatement_id: UUID | None = None


class PointInTimeSelectionError(ValueError):
    """Raised when the restatement history is ambiguous or inconsistent."""


def select_observation_as_of(
    candidate: ObservationCandidate,
    *,
    original_approved_at: datetime,
    as_of_date: date,
    restatements: tuple[IssuerRestatement, ...] = (),
) -> ObservationAsOfSnapshot:
    """Select the latest approved, published issuer value knowable by as_of_date.

    Analyst-authored ObservationRevision records are intentionally not accepted
    here: an analyst correction is not an issuer restatement. The caller must
    provide only restatements approved under the independent review workflow.
    """
    if original_approved_at.tzinfo is None or original_approved_at.utcoffset() is None:
        raise PointInTimeSelectionError("original_approved_at must include a timezone")
    if original_approved_at < candidate.source.retrieved_at:
        raise PointInTimeSelectionError(
            "Original observation cannot be approved before its source is retrieved"
        )
    if original_approved_at < candidate.submitted_at:
        raise PointInTimeSelectionError(
            "Original observation cannot be approved before it is submitted"
        )
    if original_approved_at.date() < (
        candidate.source.publication_date or candidate.submitted_at.date()
    ):
        raise PointInTimeSelectionError("Original observation approval predates its source")
    if original_approved_at.date() > as_of_date:
        raise PointInTimeSelectionError("Original observation was not approved by the as-of date")

    eligible: list[IssuerRestatement] = []
    seen_ids: set[UUID] = set()
    for item in restatements:
        if not isinstance(item, IssuerRestatement):
            raise PointInTimeSelectionError("Restatement history may contain only issuer restatement records")
        if item.id in seen_ids:
            raise PointInTimeSelectionError("Duplicate restatement ID in history")
        seen_ids.add(item.id)
        if item.candidate_id != candidate.id:
            raise PointInTimeSelectionError("Restatement belongs to a different candidate")
        if item.approved_by == candidate.submitted_by:
            raise PointInTimeSelectionError(
                "Restatement must be independently approved by someone other than the submitter"
            )
        if item.approved_at < item.source.retrieved_at:
            raise PointInTimeSelectionError(
                "Restatement cannot be approved before its source is retrieved"
            )
        if item.published_at <= as_of_date and item.approved_at.date() <= as_of_date:
            eligible.append(item)

    eligible.sort(key=lambda item: (item.published_at, item.restatement_number))
    if len({item.published_at for item in eligible}) != len(eligible):
        raise PointInTimeSelectionError("Multiple eligible restatements share a publication date")

    previous_id: UUID | None = None
    expected_number = 1
    for item in eligible:
        if item.restatement_number != expected_number:
            raise PointInTimeSelectionError("Eligible restatement history has a sequence gap")
        if item.supersedes_restatement_id != previous_id:
            raise PointInTimeSelectionError("Restatement chain is inconsistent")
        previous_id = item.id
        expected_number += 1

    if not eligible:
        return ObservationAsOfSnapshot(
            candidate_id=candidate.id,
            as_of_date=as_of_date,
            value=candidate.value,
            missing_reason=candidate.missing_reason,
            version_kind="original_reported",
            source_reference=candidate.source,
            source_published_at=candidate.source.publication_date or candidate.submitted_at.date(),
            approved_at=original_approved_at,
        )

    latest = eligible[-1]
    return ObservationAsOfSnapshot(
        candidate_id=candidate.id,
        as_of_date=as_of_date,
        value=latest.value,
        missing_reason=latest.missing_reason,
        version_kind="issuer_restatement",
        source_reference=latest.source,
        source_published_at=latest.published_at,
        approved_at=latest.approved_at,
        restatement_id=latest.id,
    )
