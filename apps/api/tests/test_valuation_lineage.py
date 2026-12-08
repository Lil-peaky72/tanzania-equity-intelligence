from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.domains.governance.evidence import EvidenceArtifact, SourceRightsStatus
from app.domains.governance.models import ObservationCandidate, ReviewStatus, SourceReference
from app.domains.governance.review import ReviewTransitionError, decide_review, submit_for_review
from app.domains.governance.validation import validate_candidate, validate_revision
from app.domains.governance.revisions import create_observation_revision
from app.domains.governance.valuation_lineage import build_approved_observation_lineage


NOW = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)
HASH = "a" * 64


def make_candidate(*, artifact_id=None, document_sha256=None):
    return ObservationCandidate(
        concept_code="REVENUE",
        issuer_code="TBL",
        period_start=date(2025, 1, 1),
        period_end=date(2025, 12, 31),
        value=Decimal("1250000000.00"),
        currency_code="TZS",
        unit="currency",
        scale="units",
        reported_label="Revenue",
        source=SourceReference(
            source_name="Issuer annual report",
            source_url="https://example.com/report.pdf",
            evidence_artifact_id=artifact_id,
            document_sha256=document_sha256,
            document_title="Annual report 2025",
            publication_date=date(2026, 3, 1),
            retrieved_at=NOW,
            locator="Page 84, consolidated income statement",
        ),
        submitted_by="analyst-01",
        submitted_at=NOW,
    )


def approved_bundle(candidate, *, revision=None):
    report = (
        validate_revision(candidate, revision, checked_at=NOW)
        if revision is not None
        else validate_candidate(candidate, checked_at=NOW)
    )
    validation = submit_for_review(
        candidate, report, actor_id="validator-02", decided_at=NOW, revision=revision
    )
    approval = decide_review(
        candidate,
        report,
        reviewer_id="reviewer-03",
        validation=validation,
        decision=ReviewStatus.APPROVED,
        decided_at=NOW,
        revision=revision,
    )
    return report, validation, approval


def test_builds_lineage_only_from_independently_approved_candidate():
    candidate = make_candidate()
    report, validation, approval = approved_bundle(candidate)

    lineage = build_approved_observation_lineage(candidate, report, validation, approval)

    assert lineage.candidate_id == candidate.id
    assert lineage.revision_id is None
    assert lineage.value == Decimal("1250000000.00")
    assert lineage.validated_by == "validator-02"
    assert lineage.approved_by == "reviewer-03"
    assert lineage.source_locator == "Page 84, consolidated income statement"


def test_lineage_uses_exact_approved_correction_revision():
    candidate = make_candidate()
    revision = create_observation_revision(
        candidate,
        value=Decimal("1200000000.00"),
        missing_reason=None,
        correction_reason="Reconciled to the source statement.",
        actor_id="analyst-02",
        created_at=NOW,
    )
    report, validation, approval = approved_bundle(candidate, revision=revision)

    lineage = build_approved_observation_lineage(
        candidate, report, validation, approval, revision=revision
    )

    assert lineage.revision_id == revision.id
    assert lineage.value == Decimal("1200000000.00")
    assert candidate.value == Decimal("1250000000.00")


def test_rejects_pending_or_rejected_approval():
    candidate = make_candidate()
    report, validation, approval = approved_bundle(candidate)

    with pytest.raises(ReviewTransitionError, match="final approved"):
        build_approved_observation_lineage(
            candidate, report, validation, validation
        )

    rejected = decide_review(
        candidate,
        report,
        reviewer_id="reviewer-03",
        validation=validation,
        decision=ReviewStatus.REJECTED,
        decided_at=NOW,
        reason="Insufficient support.",
    )
    with pytest.raises(ReviewTransitionError, match="final approved"):
        build_approved_observation_lineage(candidate, report, validation, rejected)


def test_rejects_approval_for_different_validation_report():
    candidate = make_candidate()
    report, validation, approval = approved_bundle(candidate)
    other_report = validate_candidate(candidate, checked_at=NOW)

    with pytest.raises(ReviewTransitionError, match="different validation report"):
        build_approved_observation_lineage(
            candidate, other_report, validation, approval
        )


def test_linked_artifact_must_match_candidate_and_hash():
    artifact_id = uuid4()
    candidate = make_candidate(artifact_id=artifact_id, document_sha256=HASH)
    report, validation, approval = approved_bundle(candidate)
    artifact = EvidenceArtifact(
        id=artifact_id,
        source_name="Issuer annual report",
        title="Annual report 2025",
        media_type="application/pdf",
        byte_size=4096,
        sha256=HASH,
        private_storage_key="issuer-reports/tbl/2025/report.pdf",
        retrieved_at=NOW,
        rights_status=SourceRightsStatus.UNASSESSED,
    )

    lineage = build_approved_observation_lineage(
        candidate, report, validation, approval, artifact=artifact
    )
    assert lineage.evidence_artifact_id == artifact_id
    assert lineage.evidence_sha256 == HASH
    assert lineage.source_rights_status is SourceRightsStatus.UNASSESSED

    wrong_hash_artifact = artifact.model_copy(update={"sha256": "b" * 64})
    with pytest.raises(ReviewTransitionError, match="hash does not match"):
        build_approved_observation_lineage(
            candidate, report, validation, approval, artifact=wrong_hash_artifact
        )


def test_linked_artifact_cannot_be_omitted_or_substituted():
    artifact_id = uuid4()
    candidate = make_candidate(artifact_id=artifact_id)
    report, validation, approval = approved_bundle(candidate)

    with pytest.raises(ReviewTransitionError, match="must be supplied and match"):
        build_approved_observation_lineage(candidate, report, validation, approval)


def test_lineage_is_immutable_and_rejects_unknown_fields():
    candidate = make_candidate()
    report, validation, approval = approved_bundle(candidate)
    lineage = build_approved_observation_lineage(candidate, report, validation, approval)

    with pytest.raises(ValidationError):
        lineage.value = Decimal("1")
    with pytest.raises(ValidationError):
        type(lineage).model_validate({**lineage.model_dump(), "is_verified": True})
