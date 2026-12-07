from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.domains.governance.models import (
    IssueSeverity,
    ObservationCandidate,
    ReviewStatus,
    ValidationIssue,
    ValidationReport,
    SourceReference,
)
from app.domains.governance.review import (
    ReviewTransitionError,
    decide_review,
    submit_for_review,
)
from app.domains.governance.validation import validate_candidate


NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)


def make_candidate(**overrides: object) -> ObservationCandidate:
    values: dict[str, object] = {
        "concept_code": "REVENUE",
        "issuer_code": "TBL",
        "period_start": date(2025, 1, 1),
        "period_end": date(2025, 12, 31),
        "value": Decimal("1250000000.00"),
        "currency_code": "TZS",
        "unit": "currency",
        "scale": "units",
        "reported_label": "Revenue",
        "source": SourceReference(
            source_name="Issuer annual report",
            source_url="https://example.com/report.pdf",
            document_title="Annual report 2025",
            publication_date=date(2026, 3, 1),
            retrieved_at=NOW,
            locator="Page 84, Consolidated income statement",
        ),
        "submitted_by": "analyst-01",
        "submitted_at": NOW,
    }
    values.update(overrides)
    return ObservationCandidate(**values)


def test_candidate_preserves_zero_as_a_value_and_flags_it_for_review() -> None:
    candidate = make_candidate(value=Decimal("0"))
    report = validate_candidate(candidate, checked_at=NOW)

    assert candidate.value == Decimal("0")
    assert any(issue.rule_code == "value.zero_review" for issue in report.issues)
    assert not report.has_errors


def test_missing_value_requires_explicit_reason() -> None:
    with pytest.raises(ValidationError, match="missing_reason is required"):
        make_candidate(value=None)


def test_period_end_cannot_precede_period_start() -> None:
    with pytest.raises(ValidationError, match="period_end must be on or after"):
        make_candidate(period_end=date(2024, 12, 31))


def test_source_evidence_model_is_immutable() -> None:
    candidate = make_candidate()
    with pytest.raises(ValidationError):
        candidate.value = Decimal("1")


def test_submitter_cannot_review_own_observation() -> None:
    candidate = make_candidate()
    report = validate_candidate(candidate, checked_at=NOW)

    with pytest.raises(ReviewTransitionError, match="submitter cannot validate"):
        submit_for_review(candidate, report, actor_id="analyst-01", decided_at=NOW)


def test_independent_reviewer_can_validate_and_approve() -> None:
    candidate = make_candidate()
    report = validate_candidate(candidate, checked_at=NOW)

    validation = submit_for_review(candidate, report, actor_id="reviewer-02", decided_at=NOW)
    assert validation.status is ReviewStatus.VALIDATED
    assert validation.validated_by == "reviewer-02"

    approved = decide_review(
        candidate,
        report,
        reviewer_id="reviewer-03",
        validated_by=validation.validated_by,
        current_status=ReviewStatus.VALIDATED,
        decision=ReviewStatus.APPROVED,
        decided_at=NOW,
    )
    assert approved.status is ReviewStatus.APPROVED
    assert approved.decision is not None
    assert approved.decision.validation_report_id == report.id


def test_validator_cannot_make_final_decision() -> None:
    candidate = make_candidate()
    report = validate_candidate(candidate, checked_at=NOW)
    validation = submit_for_review(candidate, report, actor_id="reviewer-02", decided_at=NOW)

    with pytest.raises(ReviewTransitionError, match="validator cannot make the final decision"):
        decide_review(
            candidate,
            report,
            reviewer_id="reviewer-02",
            validated_by=validation.validated_by,
            current_status=ReviewStatus.VALIDATED,
            decision=ReviewStatus.APPROVED,
            decided_at=NOW,
        )


def test_final_decision_requires_recorded_validator() -> None:
    candidate = make_candidate()
    report = validate_candidate(candidate, checked_at=NOW)

    with pytest.raises(ReviewTransitionError, match="recorded validator is required"):
        decide_review(
            candidate,
            report,
            reviewer_id="reviewer-03",
            validated_by=None,
            current_status=ReviewStatus.VALIDATED,
            decision=ReviewStatus.APPROVED,
            decided_at=NOW,
        )


def test_rejection_requires_reason() -> None:
    candidate = make_candidate()
    report = validate_candidate(candidate, checked_at=NOW)

    with pytest.raises(ReviewTransitionError, match="documented reason"):
        decide_review(
            candidate,
            report,
            reviewer_id="reviewer-03",
            validated_by="reviewer-02",
            current_status=ReviewStatus.VALIDATED,
            decision=ReviewStatus.REJECTED,
            decided_at=NOW,
        )


def test_error_level_validation_issue_blocks_approval() -> None:
    candidate = make_candidate()
    base_report = validate_candidate(candidate, checked_at=NOW)
    report = ValidationReport(
        candidate_id=candidate.id,
        checked_at=NOW,
        ruleset_version=base_report.ruleset_version,
        issues=(
            *base_report.issues,
            ValidationIssue(
                rule_code="test.blocking",
                severity=IssueSeverity.ERROR,
                message="Synthetic test failure.",
            ),
        ),
    )

    with pytest.raises(ReviewTransitionError, match="cannot be approved"):
        decide_review(
            candidate,
            report,
            reviewer_id="reviewer-03",
            validated_by="reviewer-02",
            current_status=ReviewStatus.VALIDATED,
            decision=ReviewStatus.APPROVED,
            decided_at=NOW,
        )


def test_final_decision_requires_validated_state() -> None:
    candidate = make_candidate()
    report = validate_candidate(candidate, checked_at=NOW)

    with pytest.raises(ReviewTransitionError, match="Only validated candidates"):
        decide_review(
            candidate,
            report,
            reviewer_id="reviewer-02",
            validated_by="reviewer-01",
            current_status=ReviewStatus.PENDING,
            decision=ReviewStatus.APPROVED,
            decided_at=NOW,
        )


def test_source_timestamps_must_include_timezone() -> None:
    with pytest.raises(ValidationError, match="retrieved_at must include a timezone"):
        SourceReference(
            source_name="Issuer annual report",
            retrieved_at=datetime(2026, 12, 7, 12, 0),
            locator="Page 1",
        )


def test_submission_timestamp_must_include_timezone() -> None:
    with pytest.raises(ValidationError, match="submitted_at must include a timezone"):
        make_candidate(submitted_at=datetime(2026, 12, 7, 12, 0))


def test_extraction_run_requires_linked_source_artifact() -> None:
    from uuid import uuid4

    with pytest.raises(ValidationError, match="requires a linked evidence_artifact_id"):
        make_candidate(extraction_run_id=uuid4())
