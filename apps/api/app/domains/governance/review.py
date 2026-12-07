from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from .models import (
    ObservationCandidate,
    ReviewDecision,
    ReviewStatus,
    ValidationReport,
)


class ReviewTransitionError(ValueError):
    """Raised when a candidate cannot move to the requested review state."""


@dataclass(frozen=True)
class ReviewOutcome:
    candidate_id: UUID
    status: ReviewStatus
    validated_by: str | None = None
    decision: ReviewDecision | None = None


def submit_for_review(
    candidate: ObservationCandidate,
    report: ValidationReport,
    *,
    actor_id: str,
    decided_at: datetime,
) -> ReviewOutcome:
    if report.candidate_id != candidate.id:
        raise ReviewTransitionError("Validation report belongs to a different candidate.")
    if report.has_errors:
        raise ReviewTransitionError("Candidates with validation errors cannot enter human approval.")
    if actor_id == candidate.submitted_by:
        raise ReviewTransitionError("The submitter cannot validate their own observation.")
    return ReviewOutcome(
        candidate_id=candidate.id,
        status=ReviewStatus.VALIDATED,
        validated_by=actor_id,
    )


def decide_review(
    candidate: ObservationCandidate,
    report: ValidationReport,
    *,
    reviewer_id: str,
    validated_by: str | None,
    current_status: ReviewStatus,
    decision: ReviewStatus,
    decided_at: datetime,
    reason: str | None = None,
) -> ReviewOutcome:
    if current_status is not ReviewStatus.VALIDATED:
        raise ReviewTransitionError("Only validated candidates can receive a final review decision.")
    if decision not in (ReviewStatus.APPROVED, ReviewStatus.REJECTED):
        raise ReviewTransitionError("Final review decision must be approved or rejected.")
    if report.candidate_id != candidate.id:
        raise ReviewTransitionError("Validation report belongs to a different candidate.")
    if report.has_errors and decision is ReviewStatus.APPROVED:
        raise ReviewTransitionError("A candidate with validation errors cannot be approved.")
    if not validated_by:
        raise ReviewTransitionError("A recorded validator is required before the final decision.")
    if validated_by == candidate.submitted_by:
        raise ReviewTransitionError("Maker-checker rule: submitter cannot validate their own record.")
    if reviewer_id == candidate.submitted_by:
        raise ReviewTransitionError("Maker-checker rule: submitter cannot approve or reject their own record.")
    if reviewer_id == validated_by:
        raise ReviewTransitionError("Maker-checker rule: validator cannot make the final decision.")
    if decision is ReviewStatus.REJECTED and not reason:
        raise ReviewTransitionError("A rejection requires a documented reason.")

    result = ReviewDecision(
        candidate_id=candidate.id,
        decision=decision,
        actor_id=reviewer_id,
        decided_at=decided_at,
        reason=reason,
        validation_report_id=report.id,
    )
    return ReviewOutcome(candidate_id=candidate.id, status=decision, decision=result)
