from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from .models import (
    IssueSeverity,
    ObservationCandidate,
    ValidationIssue,
    ValidationReport,
)
from .revisions import ObservationRevision

RULESET_VERSION = "1.0.0"


def _validate_observation(
    candidate: ObservationCandidate,
    *,
    value: Decimal | None,
    observation_revision_id: UUID | None = None,
    checked_at: datetime,
) -> ValidationReport:
    issues: list[ValidationIssue] = []

    if value is not None and not value.is_finite():
        issues.append(
            ValidationIssue(
                rule_code="value.finite",
                severity=IssueSeverity.ERROR,
                message="Observation value must be a finite decimal.",
            )
        )

    if candidate.source.publication_date and (
        candidate.source.publication_date > candidate.source.retrieved_at.date()
    ):
        issues.append(
            ValidationIssue(
                rule_code="source.publication_after_retrieval",
                severity=IssueSeverity.WARNING,
                message="Source publication date is later than the retrieval date; verify source metadata.",
            )
        )

    if value == Decimal("0"):
        issues.append(
            ValidationIssue(
                rule_code="value.zero_review",
                severity=IssueSeverity.INFO,
                message="Zero is retained as reported; confirm it is not a missing-value placeholder.",
            )
        )

    return ValidationReport(
        candidate_id=candidate.id,
        observation_revision_id=observation_revision_id,
        checked_at=checked_at,
        ruleset_version=RULESET_VERSION,
        issues=tuple(issues),
    )


def validate_candidate(
    candidate: ObservationCandidate,
    *,
    checked_at: datetime | None = None,
) -> ValidationReport:
    """Run deterministic structural checks; warnings never rewrite source values."""
    validation_time = _validation_time(candidate, checked_at=checked_at)
    return _validate_observation(
        candidate,
        value=candidate.value,
        checked_at=validation_time,
    )


def validate_revision(
    candidate: ObservationCandidate,
    revision: ObservationRevision,
    *,
    checked_at: datetime | None = None,
) -> ValidationReport:
    """Validate a correction revision while retaining its extraction candidate."""
    if revision.candidate_id != candidate.id:
        raise ValueError("Observation revision belongs to a different candidate.")

    validation_time = _validation_time(
        candidate,
        checked_at=checked_at,
        revision=revision,
    )
    return _validate_observation(
        candidate,
        value=revision.value,
        observation_revision_id=revision.id,
        checked_at=validation_time,
    )


def _validation_time(
    candidate: ObservationCandidate,
    *,
    checked_at: datetime | None,
    revision: ObservationRevision | None = None,
) -> datetime:
    timestamp = checked_at if checked_at is not None else datetime.now(UTC)
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("checked_at must include a timezone.")
    if revision is not None and revision.created_at < candidate.submitted_at:
        raise ValueError("Observation revision cannot predate its observation candidate.")
    if timestamp < candidate.submitted_at:
        raise ValueError("Validation cannot predate its observation candidate.")
    if revision is not None and timestamp < revision.created_at:
        raise ValueError("Validation cannot predate its observation revision.")
    return timestamp
