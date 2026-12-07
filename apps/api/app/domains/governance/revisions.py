from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import Field, field_validator, model_validator

from .models import EvidenceModel, ObservationCandidate


class ObservationRevision(EvidenceModel):
    """An immutable analyst correction linked to its original extraction candidate."""

    id: UUID = Field(default_factory=uuid4)
    candidate_id: UUID
    revision_number: Annotated[int, Field(gt=0)]
    value: Decimal | None
    missing_reason: Annotated[str | None, Field(max_length=500)] = None
    supersedes_revision_id: UUID | None = None
    correction_reason: Annotated[str, Field(min_length=1, max_length=1000)]
    created_by: Annotated[str, Field(min_length=1, max_length=200)]
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def created_at_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("created_at must include a timezone")
        return value

    @model_validator(mode="after")
    def validate_value_and_correction_reason(self) -> "ObservationRevision":
        if self.value is None and not self.missing_reason:
            raise ValueError("missing_reason is required when value is absent")
        if self.value is not None and self.missing_reason is not None:
            raise ValueError("missing_reason must be absent when a value is supplied")
        if not self.correction_reason:
            raise ValueError("correction_reason is required")
        if self.revision_number == 1 and self.supersedes_revision_id is not None:
            raise ValueError("The first revision cannot supersede another revision.")
        if self.revision_number > 1 and self.supersedes_revision_id is None:
            raise ValueError("Subsequent revisions must identify the prior revision.")
        if self.supersedes_revision_id == self.id:
            raise ValueError("A revision cannot supersede itself.")
        return self


class RevisionTransitionError(ValueError):
    """Raised when a correction cannot be applied to the current revision."""


def create_observation_revision(
    candidate: ObservationCandidate,
    *,
    value: Decimal | None,
    missing_reason: str | None,
    correction_reason: str,
    actor_id: str,
    created_at: datetime,
    current_revision: ObservationRevision | None = None,
) -> ObservationRevision:
    """Create a new correction revision without changing the extraction candidate."""
    if created_at.tzinfo is None or created_at.utcoffset() is None:
        raise RevisionTransitionError("Correction timestamp must include a timezone.")
    if created_at < candidate.submitted_at:
        raise RevisionTransitionError("A correction cannot predate its extraction candidate.")
    if current_revision is not None and current_revision.candidate_id != candidate.id:
        raise RevisionTransitionError(
            "The current revision belongs to a different extraction candidate."
        )
    if current_revision is not None and created_at < current_revision.created_at:
        raise RevisionTransitionError(
            "A correction cannot predate the revision it supersedes."
        )

    current_value = (
        current_revision.value if current_revision is not None else candidate.value
    )
    current_missing_reason = (
        current_revision.missing_reason
        if current_revision is not None
        else candidate.missing_reason
    )
    if value == current_value and missing_reason == current_missing_reason:
        raise RevisionTransitionError("A correction must change the observation value.")

    return ObservationRevision(
        candidate_id=candidate.id,
        revision_number=(
            current_revision.revision_number + 1 if current_revision is not None else 1
        ),
        value=value,
        missing_reason=missing_reason,
        supersedes_revision_id=current_revision.id if current_revision else None,
        correction_reason=correction_reason,
        created_by=actor_id,
        created_at=created_at,
    )
