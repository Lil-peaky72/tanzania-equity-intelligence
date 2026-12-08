"""Revision, validation, review and approved-observation use cases.

All history records are append-only. Validation is deterministic and never
approves data; approval is a separate maker-checker action.
"""
from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.application.issuer_reports.context import (
    ActorContext, AuthorizationError, ConflictError, InvalidInputError,
    NotFoundError, Role,
)
from app.application.issuer_reports.validation import validate_candidate
from app.domains.governance.models import (
    EvidenceModel, ObservationCandidate, ReviewStatus, ValidationReport,
)


class RevisionCommand(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)
    value: Decimal | None
    missing_reason: str | None = Field(default=None, max_length=500)
    reported_label: str = Field(min_length=1, max_length=300)
    locator: str = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=10, max_length=1000)


class CandidateRevision(EvidenceModel):
    id: UUID = Field(default_factory=uuid4)
    candidate_id: UUID
    revision_number: int = Field(gt=0)
    value: Decimal | None
    missing_reason: str | None = None
    reported_label: str
    source_locator: str
    reason: str
    created_by: str
    created_at: datetime


class ValidationRecord(EvidenceModel):
    id: UUID
    candidate_id: UUID
    revision_id: UUID | None = None
    ruleset_version: str
    result: str
    findings: tuple[dict[str, Any], ...] = ()
    checked_by: str
    checked_at: datetime


class ReviewRecord(EvidenceModel):
    id: UUID
    candidate_id: UUID
    revision_id: UUID | None = None
    validation_report_id: UUID
    decision: str
    reason: str | None = None
    reviewer_id: str
    decided_at: datetime


class ReviewCommand(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)
    validation_report_id: UUID
    decision: str
    reason: str | None = Field(default=None, max_length=1000)


def _now() -> datetime:
    return datetime.now(UTC)


def _require(ctx: ActorContext, role: Role, issuer_code: str, action: str) -> None:
    if not ctx.has_any_role_for_issuer({role}, issuer_code):
        raise AuthorizationError(f"Not permitted to {action} for issuer {issuer_code}.")


def _current_revision(store, candidate_id: UUID) -> CandidateRevision | None:
    rows = store.list_revisions(candidate_id)
    return rows[-1] if rows else None


def create_revision(store, ctx: ActorContext, candidate_id: UUID,
                    command: RevisionCommand) -> CandidateRevision:
    candidate = store.get_candidate(candidate_id)
    if candidate is None:
        raise NotFoundError("Observation candidate not found.")
    _require(ctx, Role.ANALYST, candidate.issuer_code, "revise a candidate")
    if (command.value is None) == (not command.missing_reason):
        raise InvalidInputError("Provide a numeric value or a missing reason, but not both.")
    now = _now()
    with store.transaction():
        store.lock_candidate(candidate_id)
        latest = store.list_revisions(candidate_id)
        revision = CandidateRevision(
            candidate_id=candidate_id,
            revision_number=(latest[-1].revision_number + 1 if latest else 1),
            value=command.value, missing_reason=command.missing_reason,
            reported_label=command.reported_label, source_locator=command.locator,
            reason=command.reason, created_by=ctx.actor_id, created_at=now,
        )
        store.add_revision(revision)
        store.append_workflow_audit(
            ctx, "observation_candidate", candidate_id, "candidate.revised",
            now, {"revision_id": str(revision.id), "revision_number": str(revision.revision_number)},
        )
    return revision


def validate_observation(store, ctx: ActorContext, candidate_id: UUID,
                         revision_id: UUID | None = None) -> ValidationRecord:
    candidate = store.get_candidate(candidate_id)
    if candidate is None:
        raise NotFoundError("Observation candidate not found.")
    _require(ctx, Role.VALIDATOR, candidate.issuer_code, "validate a candidate")
    report_id = store.get_candidate_report_id(candidate_id)
    report = store.get_report(report_id) if report_id else None
    if report is None:
        raise NotFoundError("Issuer report for candidate was not found.")
    revision = store.get_revision(revision_id) if revision_id else None
    if revision_id and (revision is None or revision.candidate_id != candidate_id):
        raise NotFoundError("Candidate revision not found.")
    if ctx.actor_id == candidate.submitted_by:
        raise AuthorizationError("Maker-checker: candidate submitter cannot validate.")
    if revision and ctx.actor_id == revision.created_by:
        raise AuthorizationError("Maker-checker: revision author cannot validate.")
    # Validate the exact proposed revision without mutating the immutable candidate.
    subject = candidate
    if revision:
        subject = candidate.model_copy(update={
            "value": revision.value, "missing_reason": revision.missing_reason,
            "reported_label": revision.reported_label,
            "source": candidate.source.model_copy(update={"locator": revision.source_locator}),
        })
    now = _now()
    result = validate_candidate(
        report, subject, checked_at=now,
        existing_candidates=store.list_candidates(report_id),
    )
    findings = tuple(issue.model_dump(mode="json") for issue in result.issues)
    outcome = "failed" if result.has_errors else ("warning" if findings else "passed")
    with store.transaction():
        record = ValidationRecord(
            id=result.id, candidate_id=candidate_id, revision_id=revision_id,
            ruleset_version=result.ruleset_version, result=outcome, findings=findings,
            checked_by=ctx.actor_id, checked_at=now,
        )
        store.add_validation_record(record)
        store.append_workflow_audit(
            ctx, "observation_candidate", candidate_id, "candidate.validated",
            now, {"validation_report_id": str(record.id), "result": outcome},
        )
    return record


def decide_review(store, ctx: ActorContext, candidate_id: UUID,
                  command: ReviewCommand) -> ReviewRecord:
    candidate = store.get_candidate(candidate_id)
    if candidate is None:
        raise NotFoundError("Observation candidate not found.")
    _require(ctx, Role.REVIEWER, candidate.issuer_code, "make a final review decision")
    validation = store.get_validation_record(command.validation_report_id)
    if validation is None or validation.candidate_id != candidate_id:
        raise NotFoundError("Validation report not found for this candidate.")
    revision = store.get_revision(validation.revision_id) if validation.revision_id else None
    if command.decision not in {"approved", "rejected"}:
        raise InvalidInputError("Decision must be approved or rejected.")
    if command.decision == "rejected" and not (command.reason and command.reason.strip()):
        raise InvalidInputError("A rejection requires a documented reason.")
    if command.decision == "approved" and validation.result == "failed":
        raise ConflictError("A failed validation cannot be approved.")
    if ctx.actor_id in {candidate.submitted_by, validation.checked_by}:
        raise AuthorizationError("Maker-checker: submitter or validator cannot make final decision.")
    if revision and ctx.actor_id == revision.created_by:
        raise AuthorizationError("Maker-checker: revision author cannot make final decision.")
    now = _now()
    with store.transaction():
        store.lock_candidate(candidate_id)
        existing = store.get_review_decision(candidate_id, validation.revision_id)
        if existing is not None:
            raise ConflictError("A final decision already exists for this candidate revision.")
        record = ReviewRecord(
            id=uuid4(), candidate_id=candidate_id, revision_id=validation.revision_id,
            validation_report_id=validation.id, decision=command.decision,
            reason=command.reason, reviewer_id=ctx.actor_id, decided_at=now,
        )
        store.add_review_record(record)
        store.append_workflow_audit(
            ctx, "observation_candidate", candidate_id, f"candidate.{command.decision}",
            now, {"review_decision_id": str(record.id), "revision_id": str(record.revision_id or "")},
        )
    return record


def list_approved_observations(store, ctx: ActorContext, report_id: UUID):
    report = store.get_report(report_id)
    if report is None:
        raise NotFoundError("Issuer report not found.")
    if not ctx.has_any_role_for_issuer(
        {Role.READER, Role.ANALYST, Role.VALIDATOR, Role.REVIEWER, Role.DATA_ADMIN},
        report.issuer_code,
    ):
        raise AuthorizationError(f"Not permitted to read approved observations for issuer {report.issuer_code}.")
    # Adapter query returns only the latest final decision per candidate, and
    # only approved decisions. Pending/rejected/unreviewed candidates never leak.
    return store.list_approved_observations(report_id)
