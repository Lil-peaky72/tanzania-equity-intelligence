from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from .models import (
    ObservationCandidate,
    ReviewDecision,
    ReviewStatus,
    ValidationReport,
)
from .revisions import ObservationRevision


class ReviewTransitionError(ValueError):
    """Raised when a candidate cannot move to the requested review state."""


@dataclass(frozen=True)
class ReviewOutcome:
    candidate_id: UUID
    status: ReviewStatus
    observation_revision_id: UUID | None = None
    validated_by: str | None = None
    validated_at: datetime | None = None
    validation_report_id: UUID | None = None
    decision: ReviewDecision | None = None


def _validate_revision_reference(
    candidate: ObservationCandidate,
    report: ValidationReport,
    revision: ObservationRevision | None,
) -> None:
    if revision is None:
        if report.observation_revision_id is not None:
            raise ReviewTransitionError(
                "A validation report for a correction requires that exact revision."
            )
        return
    if revision.candidate_id != candidate.id:
        raise ReviewTransitionError(
            "Observation revision belongs to a different candidate."
        )
    if report.observation_revision_id != revision.id:
        raise ReviewTransitionError(
            "Validation report belongs to a different observation revision."
        )


def _validate_evidence_chronology(
    candidate: ObservationCandidate,
    report: ValidationReport,
    revision: ObservationRevision | None,
) -> None:
    if revision is not None and revision.created_at < candidate.submitted_at:
        raise ReviewTransitionError(
            "Observation revision cannot predate its observation candidate."
        )
    if report.checked_at < candidate.submitted_at:
        raise ReviewTransitionError(
            "Validation report cannot predate its observation candidate."
        )
    if revision is not None and report.checked_at < revision.created_at:
        raise ReviewTransitionError(
            "Validation report cannot predate its observation revision."
        )


def _normalized_actor(actor_id: str, *, role: str) -> str:
    actor = actor_id.strip()
    if not actor:
        raise ReviewTransitionError(f"A {role} actor is required.")
    return actor


def _require_timezone_aware(value: datetime, *, action: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ReviewTransitionError(f"{action} timestamp must include a timezone.")


def submit_for_review(
    candidate: ObservationCandidate,
    report: ValidationReport,
    *,
    actor_id: str,
    decided_at: datetime,
    revision: ObservationRevision | None = None,
) -> ReviewOutcome:
    if report.candidate_id != candidate.id:
        raise ReviewTransitionError("Validation report belongs to a different candidate.")
    _validate_revision_reference(candidate, report, revision)
    _validate_evidence_chronology(candidate, report, revision)
    validator_id = _normalized_actor(actor_id, role="validator")
    _require_timezone_aware(decided_at, action="Validation")
    if decided_at < report.checked_at:
        raise ReviewTransitionError("Validation cannot predate its validation report.")
    if report.has_errors:
        raise ReviewTransitionError("Candidates with validation errors cannot enter human approval.")
    if validator_id == candidate.submitted_by:
        raise ReviewTransitionError("The submitter cannot validate their own observation.")
    if revision is not None and validator_id == revision.created_by:
        raise ReviewTransitionError("The correction author cannot validate their own revision.")
    return ReviewOutcome(
        candidate_id=candidate.id,
        status=ReviewStatus.VALIDATED,
        observation_revision_id=revision.id if revision else None,
        validated_by=validator_id,
        validated_at=decided_at,
        validation_report_id=report.id,
    )


def decide_review(
    candidate: ObservationCandidate,
    report: ValidationReport,
    *,
    reviewer_id: str,
    validation: ReviewOutcome,
    decision: ReviewStatus,
    decided_at: datetime,
    reason: str | None = None,
    revision: ObservationRevision | None = None,
) -> ReviewOutcome:
    if validation.status is not ReviewStatus.VALIDATED:
        raise ReviewTransitionError("Only validated candidates can receive a final review decision.")
    if decision not in (ReviewStatus.APPROVED, ReviewStatus.REJECTED):
        raise ReviewTransitionError("Final review decision must be approved or rejected.")
    if report.candidate_id != candidate.id:
        raise ReviewTransitionError("Validation report belongs to a different candidate.")
    _validate_revision_reference(candidate, report, revision)
    _validate_evidence_chronology(candidate, report, revision)
    if validation.candidate_id != candidate.id:
        raise ReviewTransitionError("Validation outcome belongs to a different candidate.")
    if validation.observation_revision_id != (revision.id if revision else None):
        raise ReviewTransitionError("Validation outcome belongs to a different observation revision.")
    if validation.validation_report_id != report.id:
        raise ReviewTransitionError("Validation outcome references a different validation report.")
    if report.has_errors and decision is ReviewStatus.APPROVED:
        raise ReviewTransitionError("A candidate with validation errors cannot be approved.")
    if not validation.validated_by or validation.validated_at is None:
        raise ReviewTransitionError("A recorded validator is required before the final decision.")
    validator_id = _normalized_actor(validation.validated_by, role="validator")
    reviewer_id = _normalized_actor(reviewer_id, role="reviewer")
    _require_timezone_aware(validation.validated_at, action="Validation")
    _require_timezone_aware(decided_at, action="Final review")
    if validation.validated_at < report.checked_at:
        raise ReviewTransitionError(
            "Validation cannot predate its validation report."
        )
    if validation.validated_at < candidate.submitted_at:
        raise ReviewTransitionError(
            "Validation cannot predate its observation candidate."
        )
    if revision is not None and validation.validated_at < revision.created_at:
        raise ReviewTransitionError(
            "Validation cannot predate its observation revision."
        )
    if decided_at < validation.validated_at:
        raise ReviewTransitionError("Final review cannot predate the validation decision.")
    if validator_id == candidate.submitted_by:
        raise ReviewTransitionError("Maker-checker rule: submitter cannot validate their own record.")
    if revision is not None and validator_id == revision.created_by:
        raise ReviewTransitionError(
            "Maker-checker rule: correction author cannot validate their own revision."
        )
    if reviewer_id == candidate.submitted_by:
        raise ReviewTransitionError("Maker-checker rule: submitter cannot approve or reject their own record.")
    if revision is not None and reviewer_id == revision.created_by:
        raise ReviewTransitionError("Maker-checker rule: correction author cannot make the final decision.")
    if reviewer_id == validator_id:
        raise ReviewTransitionError("Maker-checker rule: validator cannot make the final decision.")
    if decision is ReviewStatus.REJECTED and not reason:
        raise ReviewTransitionError("A rejection requires a documented reason.")

    result = ReviewDecision(
        candidate_id=candidate.id,
        decision=decision,
        observation_revision_id=revision.id if revision else None,
        actor_id=reviewer_id,
        decided_at=decided_at,
        reason=reason,
        validation_report_id=report.id,
    )
    return ReviewOutcome(
        candidate_id=candidate.id,
        status=decision,
        observation_revision_id=revision.id if revision else None,
        decision=result,
    )
