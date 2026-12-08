"""Immutable lineage bundles for approved issuer observations used in research.

This module assembles already-reviewed domain objects. It does not look up
records, authenticate actors, persist approvals, or make client claims
authoritative. Callers must load these objects from a trusted server-side
repository; request-body supplied objects are not proof of approval.
"""
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import Field

from .evidence import EvidenceArtifact, SourceRightsStatus
from .models import EvidenceModel, ObservationCandidate, ReviewStatus, ValidationReport
from .review import ReviewOutcome, ReviewTransitionError, decide_review
from .revisions import ObservationRevision


class ApprovedObservationLineage(EvidenceModel):
    """A frozen, review-verified observation and its source/review references."""

    candidate_id: UUID
    revision_id: UUID | None = None
    issuer_code: str
    concept_code: str
    period_start: date
    period_end: date
    value: Decimal | None
    missing_reason: str | None = None
    currency_code: str | None = None
    unit: str
    scale: str
    reported_label: str
    source_name: str
    source_url: str | None = None
    source_locator: str
    source_published_at: date | None = None
    source_retrieved_at: datetime
    evidence_artifact_id: UUID | None = None
    evidence_sha256: Annotated[str | None, Field(pattern=r"^[a-fA-F0-9]{64}$")] = None
    source_rights_status: SourceRightsStatus = SourceRightsStatus.UNASSESSED
    validation_report_id: UUID
    validation_ruleset_version: str
    validated_by: str
    validated_at: datetime
    approved_by: str
    approved_at: datetime


def build_approved_observation_lineage(
    candidate: ObservationCandidate,
    report: ValidationReport,
    validation: ReviewOutcome,
    approval: ReviewOutcome,
    *,
    revision: ObservationRevision | None = None,
    artifact: EvidenceArtifact | None = None,
) -> ApprovedObservationLineage:
    """Verify the review chain and freeze its exact value and source lineage.

    The function re-runs the domain final-decision checks rather than trusting
    an approval-shaped object. Persistence and authenticated repository lookup
    remain the caller's responsibility.
    """
    if report.has_errors:
        raise ReviewTransitionError("Observations with validation errors cannot enter valuation lineage.")
    if validation.status is not ReviewStatus.VALIDATED:
        raise ReviewTransitionError("A validated review outcome is required.")
    if approval.status is not ReviewStatus.APPROVED or approval.decision is None:
        raise ReviewTransitionError("A final approved review outcome is required.")
    if approval.decision.decision is not ReviewStatus.APPROVED:
        raise ReviewTransitionError("The final review decision must be approved.")
    if approval.decision.candidate_id != candidate.id:
        raise ReviewTransitionError("Approval belongs to a different observation candidate.")
    if approval.decision.observation_revision_id != (revision.id if revision else None):
        raise ReviewTransitionError("Approval does not reference the exact observation revision.")
    if approval.decision.validation_report_id != report.id:
        raise ReviewTransitionError("Approval references a different validation report.")

    verified = decide_review(
        candidate,
        report,
        reviewer_id=approval.decision.actor_id,
        validation=validation,
        decision=ReviewStatus.APPROVED,
        decided_at=approval.decision.decided_at,
        reason=approval.decision.reason,
        revision=revision,
    )
    if verified.decision != approval.decision:
        raise ReviewTransitionError("Approval does not match the independently verified review chain.")

    artifact_id = candidate.source.evidence_artifact_id
    if artifact_id is not None:
        if artifact is None or artifact.id != artifact_id:
            raise ReviewTransitionError("The linked source evidence artifact must be supplied and match.")
        if candidate.source.document_sha256 and (
            candidate.source.document_sha256.lower() != artifact.sha256.lower()
        ):
            raise ReviewTransitionError("Source document hash does not match the retained evidence artifact.")
    elif artifact is not None:
        raise ReviewTransitionError("An evidence artifact cannot be attached when the candidate has no artifact reference.")

    value = revision.value if revision is not None else candidate.value
    missing_reason = revision.missing_reason if revision is not None else candidate.missing_reason
    source_url = str(candidate.source.source_url) if candidate.source.source_url else None

    return ApprovedObservationLineage(
        candidate_id=candidate.id,
        revision_id=revision.id if revision else None,
        issuer_code=candidate.issuer_code,
        concept_code=candidate.concept_code,
        period_start=candidate.period_start,
        period_end=candidate.period_end,
        value=value,
        missing_reason=missing_reason,
        currency_code=candidate.currency_code,
        unit=candidate.unit,
        scale=candidate.scale,
        reported_label=candidate.reported_label,
        source_name=candidate.source.source_name,
        source_url=source_url,
        source_locator=candidate.source.locator,
        source_published_at=candidate.source.publication_date,
        source_retrieved_at=candidate.source.retrieved_at,
        evidence_artifact_id=artifact.id if artifact else None,
        evidence_sha256=artifact.sha256 if artifact else candidate.source.document_sha256,
        source_rights_status=artifact.rights_status if artifact else SourceRightsStatus.UNASSESSED,
        validation_report_id=report.id,
        validation_ruleset_version=report.ruleset_version,
        validated_by=validation.validated_by or "",
        validated_at=validation.validated_at,  # type: ignore[arg-type]
        approved_by=approval.decision.actor_id,
        approved_at=approval.decision.decided_at,
    )
