from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from app.application.issuer_reports.context import ActorContext, AuthorizationError, ConflictError, Role
from app.application.issuer_reports.review_workflow import (
    RevisionCommand, ReviewCommand, create_revision, decide_review,
    list_approved_observations, validate_observation,
)
from app.domains.governance.evidence import EvidenceArtifact, ExtractionMethod, ExtractionRun, ExtractionStatus
from app.domains.governance.issuer_report import IssuerReport, ReportPeriodType
from app.domains.governance.models import ObservationCandidate, SourceReference


NOW = datetime(2026, 12, 8, 6, 0, tzinfo=UTC)


class Store:
    def __init__(self):
        self.report = IssuerReport(
            issuer_code="TBL", title="FY2025 Annual Report",
            period_type=ReportPeriodType.ANNUAL, period_start=date(2025,1,1),
            period_end=date(2025,12,31), reporting_currency="TZS",
            registered_by="analyst-1", registered_at=NOW,
        )
        source = SourceReference(
            source_name="TBL", document_title="Annual report", retrieved_at=NOW,
            locator="page 42", document_sha256="a"*64, evidence_artifact_id=uuid4(),
        )
        self.candidate = ObservationCandidate(
            concept_code="REVENUE", issuer_code="TBL",
            period_start=date(2025,1,1), period_end=date(2025,12,31),
            value=Decimal("100"), currency_code="TZS", unit="currency", scale="millions",
            reported_label="Revenue", source=source, submitted_by="analyst-1",
            submitted_at=NOW, extraction_run_id=uuid4(),
        )
        self.revisions = []
        self.validations = {}
        self.decisions = {}
        self.audit = []
    def transaction(self):
        from contextlib import nullcontext
        return nullcontext()
    def lock_candidate(self, candidate_id):
        assert candidate_id == self.candidate.id
    def get_candidate(self, candidate_id):
        return self.candidate if candidate_id == self.candidate.id else None
    def get_candidate_report_id(self, candidate_id):
        return self.report.id if candidate_id == self.candidate.id else None
    def get_report(self, report_id):
        return self.report if report_id == self.report.id else None
    def list_candidates(self, report_id):
        return (self.candidate,)
    def list_revisions(self, candidate_id):
        return tuple(self.revisions)
    def add_revision(self, revision):
        self.revisions.append(revision)
    def get_revision(self, revision_id):
        return next((r for r in self.revisions if r.id == revision_id), None)
    def add_validation_record(self, record):
        self.validations[record.id] = record
    def get_validation_record(self, validation_id):
        return self.validations.get(validation_id)
    def get_review_decision(self, candidate_id, revision_id):
        return self.decisions.get((candidate_id, revision_id))
    def add_review_record(self, record):
        self.decisions[(record.candidate_id, record.revision_id)] = record
    def append_workflow_audit(self, *args):
        self.audit.append(args)
    def list_approved_observations(self, report_id):
        return [r for r in self.decisions.values() if r.decision == "approved"]


def actor(user, role):
    return ActorContext(actor_id=user, roles=frozenset({role}), correlation_id=f"test-{user}")


def test_revision_validation_and_maker_checker_approval_flow():
    store = Store()
    analyst = actor("analyst-1", Role.ANALYST)
    validator = actor("validator-1", Role.VALIDATOR)
    reviewer = actor("reviewer-1", Role.REVIEWER)

    revision = create_revision(
        store, analyst, store.candidate.id,
        RevisionCommand(value=Decimal("125"), reported_label="Revenue",
                        locator="page 43", reason="Corrected transcription against source."),
    )
    assert revision.revision_number == 1
    assert revision.value == Decimal("125")

    with pytest.raises(AuthorizationError):
        validate_observation(store, analyst, store.candidate.id, revision.id)

    validation = validate_observation(store, validator, store.candidate.id, revision.id)
    assert validation.result == "passed"
    decision = decide_review(
        store, reviewer, store.candidate.id,
        ReviewCommand(validation_report_id=validation.id, decision="approved"),
    )
    assert decision.decision == "approved"
    assert list_approved_observations(store, actor("reader-1", Role.READER), store.report.id)


def test_validator_cannot_make_final_decision_and_rejection_requires_reason():
    store = Store()
    validation = validate_observation(
        store, actor("validator-1", Role.VALIDATOR), store.candidate.id
    )
    with pytest.raises(AuthorizationError):
        decide_review(
            store, actor("validator-1", Role.REVIEWER), store.candidate.id,
            ReviewCommand(validation_report_id=validation.id, decision="approved"),
        )
    from app.application.issuer_reports.context import InvalidInputError
    with pytest.raises(InvalidInputError):
        decide_review(
            store, actor("reviewer-2", Role.REVIEWER), store.candidate.id,
            ReviewCommand(validation_report_id=validation.id, decision="rejected"),
        )


def test_duplicate_final_decision_is_rejected():
    store = Store()
    validation = validate_observation(
        store, actor("validator-1", Role.VALIDATOR), store.candidate.id
    )
    reviewer = actor("reviewer-1", Role.REVIEWER)
    command = ReviewCommand(validation_report_id=validation.id, decision="approved")
    decide_review(store, reviewer, store.candidate.id, command)
    with pytest.raises(ConflictError):
        decide_review(store, reviewer, store.candidate.id, command)



def test_issuer_scoped_workflow_roles_cannot_cross_issuer_boundaries():
    store = Store()
    tbl_analyst = ActorContext(
        actor_id="tbl-analyst", roles=frozenset(), correlation_id="tbl-only",
        issuer_roles=(("TBL", Role.ANALYST),),
    )
    nmb_analyst = ActorContext(
        actor_id="nmb-analyst", roles=frozenset(), correlation_id="nmb-only",
        issuer_roles=(("NMB", Role.ANALYST),),
    )
    revision = create_revision(
        store, tbl_analyst, store.candidate.id,
        RevisionCommand(value=Decimal("125"), reported_label="Revenue",
                        locator="page 43", reason="Corrected transcription against source."),
    )
    assert revision.revision_number == 1
    with pytest.raises(AuthorizationError):
        create_revision(
            store, nmb_analyst, store.candidate.id,
            RevisionCommand(value=Decimal("130"), reported_label="Revenue",
                            locator="page 44", reason="Attempt outside assigned issuer scope."),
        )
