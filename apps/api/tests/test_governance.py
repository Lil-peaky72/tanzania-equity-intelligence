from datetime import UTC, date, datetime, timedelta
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
    ReviewOutcome,
    ReviewTransitionError,
    decide_review,
    submit_for_review,
)
from app.domains.governance.revisions import (
    ObservationRevision,
    RevisionTransitionError,
    create_observation_revision,
)
from app.domains.governance.validation import validate_candidate, validate_revision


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


def test_actor_identifiers_are_trimmed_before_independence_checks() -> None:
    candidate = make_candidate()
    report = validate_candidate(candidate, checked_at=NOW)

    with pytest.raises(ReviewTransitionError, match="submitter cannot validate"):
        submit_for_review(candidate, report, actor_id=" analyst-01 ", decided_at=NOW)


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
        validation=validation,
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
            validation=validation,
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
            validation=ReviewOutcome(
                candidate_id=candidate.id,
                status=ReviewStatus.VALIDATED,
                validated_at=NOW,
                validation_report_id=report.id,
            ),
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
            validation=ReviewOutcome(
                candidate_id=candidate.id,
                status=ReviewStatus.VALIDATED,
                validated_by="reviewer-02",
                validated_at=NOW,
                validation_report_id=report.id,
            ),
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
            validation=ReviewOutcome(
                candidate_id=candidate.id,
                status=ReviewStatus.VALIDATED,
                validated_by="reviewer-02",
                validated_at=NOW,
                validation_report_id=report.id,
            ),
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
            validation=ReviewOutcome(
                candidate_id=candidate.id,
                status=ReviewStatus.PENDING,
            ),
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


def test_correction_creates_a_new_immutable_revision_without_changing_candidate() -> None:
    candidate = make_candidate()
    revision = create_observation_revision(
        candidate,
        value=Decimal("1200000000"),
        missing_reason=None,
        correction_reason="Corrected after checking the source table.",
        actor_id="analyst-02",
        created_at=NOW,
    )
    next_revision = create_observation_revision(
        candidate,
        value=Decimal("1180000000"),
        missing_reason=None,
        correction_reason="Second correction with a clearer source transcription.",
        actor_id="analyst-03",
        created_at=NOW,
        current_revision=revision,
    )

    assert candidate.value == Decimal("1250000000.00")
    assert revision.value == Decimal("1200000000")
    assert next_revision.revision_number == 2
    assert next_revision.supersedes_revision_id == revision.id
    assert next_revision.value == Decimal("1180000000")
    with pytest.raises(ValidationError):
        revision.value = Decimal("1")


def test_revision_sequence_requires_a_prior_revision_link_after_revision_one() -> None:
    candidate = make_candidate()
    revision = create_observation_revision(
        candidate,
        value=Decimal("1200000000"),
        missing_reason=None,
        correction_reason="Corrected after checking the source table.",
        actor_id="analyst-02",
        created_at=NOW,
    )
    invalid_revision = revision.model_dump()
    invalid_revision["revision_number"] = 2
    invalid_revision["supersedes_revision_id"] = None

    with pytest.raises(ValidationError, match="Subsequent revisions must identify"):
        ObservationRevision.model_validate(invalid_revision)


def test_correction_requires_a_reason_and_a_changed_value() -> None:
    candidate = make_candidate()

    with pytest.raises(ValidationError, match="correction_reason"):
        create_observation_revision(
            candidate,
            value=Decimal("1200000000"),
            missing_reason=None,
            correction_reason=" ",
            actor_id="analyst-02",
            created_at=NOW,
        )

    with pytest.raises(RevisionTransitionError, match="must change"):
        create_observation_revision(
            candidate,
            value=candidate.value,
            missing_reason=candidate.missing_reason,
            correction_reason="No effective change.",
            actor_id="analyst-02",
            created_at=NOW,
        )


def test_revision_distinguishes_zero_from_missing_and_requires_missing_reason() -> None:
    candidate = make_candidate()

    zero_revision = create_observation_revision(
        candidate,
        value=Decimal("0"),
        missing_reason=None,
        correction_reason="The source explicitly reports zero.",
        actor_id="analyst-02",
        created_at=NOW,
    )
    assert zero_revision.value == Decimal("0")
    assert validate_revision(candidate, zero_revision, checked_at=NOW).issues[0].rule_code == "value.zero_review"

    with pytest.raises(ValidationError, match="missing_reason is required"):
        create_observation_revision(
            candidate,
            value=None,
            missing_reason=None,
            correction_reason="The source does not disclose this line.",
            actor_id="analyst-02",
            created_at=NOW,
        )

    missing_revision = create_observation_revision(
        candidate,
        value=None,
        missing_reason="Not disclosed in the source report.",
        correction_reason="The extracted amount was unsupported by the source.",
        actor_id="analyst-02",
        created_at=NOW,
    )
    assert missing_revision.value is None
    assert missing_revision.missing_reason == "Not disclosed in the source report."

    with pytest.raises(ValidationError, match="missing_reason must be absent"):
        create_observation_revision(
            candidate,
            value=Decimal("1200000000"),
            missing_reason="Not applicable to a reported value.",
            correction_reason="Corrected after checking the source table.",
            actor_id="analyst-02",
            created_at=NOW,
        )


def test_revision_validation_and_review_are_bound_to_exact_revision() -> None:
    candidate = make_candidate()
    revision = create_observation_revision(
        candidate,
        value=Decimal("1200000000"),
        missing_reason=None,
        correction_reason="Corrected after checking the source table.",
        actor_id="analyst-02",
        created_at=NOW,
    )
    report = validate_revision(candidate, revision, checked_at=NOW)

    validation = submit_for_review(
        candidate,
        report,
        actor_id="validator-03",
        decided_at=NOW,
        revision=revision,
    )
    approved = decide_review(
        candidate,
        report,
        reviewer_id="reviewer-04",
        validation=validation,
        decision=ReviewStatus.APPROVED,
        decided_at=NOW,
        revision=revision,
    )

    assert validation.observation_revision_id == revision.id
    assert approved.observation_revision_id == revision.id
    assert approved.decision is not None
    assert approved.decision.observation_revision_id == revision.id
    assert approved.decision.validation_report_id == report.id
    assert candidate.value == Decimal("1250000000.00")


def test_revision_review_rejects_missing_or_mismatched_revision_reference() -> None:
    candidate = make_candidate()
    first_revision = create_observation_revision(
        candidate,
        value=Decimal("1200000000"),
        missing_reason=None,
        correction_reason="First correction.",
        actor_id="analyst-02",
        created_at=NOW,
    )
    second_revision = create_observation_revision(
        candidate,
        value=Decimal("1180000000"),
        missing_reason=None,
        correction_reason="Follow-up correction.",
        actor_id="analyst-03",
        created_at=NOW,
        current_revision=first_revision,
    )
    report = validate_revision(candidate, first_revision, checked_at=NOW)

    with pytest.raises(ReviewTransitionError, match="requires that exact revision"):
        submit_for_review(
            candidate,
            report,
            actor_id="validator-04",
            decided_at=NOW,
        )

    with pytest.raises(ReviewTransitionError, match="different observation revision"):
        submit_for_review(
            candidate,
            report,
            actor_id="validator-04",
            decided_at=NOW,
            revision=second_revision,
        )


def test_revision_submitter_validator_and_final_reviewer_must_be_independent() -> None:
    candidate = make_candidate()
    revision = create_observation_revision(
        candidate,
        value=Decimal("1200000000"),
        missing_reason=None,
        correction_reason="Corrected after checking the source table.",
        actor_id="analyst-02",
        created_at=NOW,
    )
    report = validate_revision(candidate, revision, checked_at=NOW)

    with pytest.raises(ReviewTransitionError, match="submitter cannot validate"):
        submit_for_review(
            candidate,
            report,
            actor_id=candidate.submitted_by,
            decided_at=NOW,
            revision=revision,
        )

    with pytest.raises(ReviewTransitionError, match="correction author cannot validate"):
        submit_for_review(
            candidate,
            report,
            actor_id=revision.created_by,
            decided_at=NOW,
            revision=revision,
        )

    validation = submit_for_review(
        candidate,
        report,
        actor_id="validator-03",
        decided_at=NOW,
        revision=revision,
    )

    with pytest.raises(ReviewTransitionError, match="validator cannot make the final decision"):
        decide_review(
            candidate,
            report,
            reviewer_id="validator-03",
            validation=validation,
            decision=ReviewStatus.APPROVED,
            decided_at=NOW,
            revision=revision,
        )

    with pytest.raises(ReviewTransitionError, match="correction author cannot make the final decision"):
        decide_review(
            candidate,
            report,
            reviewer_id=revision.created_by,
            validation=validation,
            decision=ReviewStatus.APPROVED,
            decided_at=NOW,
            revision=revision,
        )


def test_final_decision_requires_validation_for_same_candidate_and_report() -> None:
    candidate = make_candidate()
    report = validate_candidate(candidate, checked_at=NOW)
    validation = submit_for_review(candidate, report, actor_id="reviewer-02", decided_at=NOW)

    with pytest.raises(ReviewTransitionError, match="different candidate"):
        decide_review(
            candidate,
            report,
            reviewer_id="reviewer-03",
            validation=ReviewOutcome(
                candidate_id=make_candidate().id,
                status=ReviewStatus.VALIDATED,
                validated_by="reviewer-02",
                validated_at=NOW,
                validation_report_id=report.id,
            ),
            decision=ReviewStatus.APPROVED,
            decided_at=NOW,
        )

    with pytest.raises(ReviewTransitionError, match="different validation report"):
        decide_review(
            candidate,
            report,
            reviewer_id="reviewer-03",
            validation=ReviewOutcome(
                candidate_id=validation.candidate_id,
                status=validation.status,
                observation_revision_id=validation.observation_revision_id,
                validated_by=validation.validated_by,
                validated_at=validation.validated_at,
                validation_report_id=None,
            ),
            decision=ReviewStatus.APPROVED,
            decided_at=NOW,
        )


def test_review_events_cannot_predate_their_evidence_or_validation() -> None:
    candidate = make_candidate()
    report = validate_candidate(candidate, checked_at=NOW)

    with pytest.raises(ReviewTransitionError, match="cannot predate its validation report"):
        submit_for_review(
            candidate,
            report,
            actor_id="reviewer-02",
            decided_at=datetime(2026, 12, 6, 12, 0, tzinfo=UTC),
        )

    validation = submit_for_review(candidate, report, actor_id="reviewer-02", decided_at=NOW)
    with pytest.raises(ReviewTransitionError, match="cannot predate the validation decision"):
        decide_review(
            candidate,
            report,
            reviewer_id="reviewer-03",
            validation=validation,
            decision=ReviewStatus.APPROVED,
            decided_at=datetime(2026, 12, 6, 12, 0, tzinfo=UTC),
        )


def test_validation_cannot_predate_candidate_or_revision() -> None:
    candidate = make_candidate()
    before_submission = NOW - timedelta(seconds=1)

    with pytest.raises(ValueError, match="cannot predate its observation candidate"):
        validate_candidate(candidate, checked_at=before_submission)

    early_candidate_report = ValidationReport(
        candidate_id=candidate.id,
        checked_at=before_submission,
        ruleset_version="test",
    )
    with pytest.raises(
        ReviewTransitionError,
        match="report cannot predate its observation candidate",
    ):
        submit_for_review(
            candidate,
            early_candidate_report,
            actor_id="validator-02",
            decided_at=NOW,
        )

    revision = create_observation_revision(
        candidate,
        value=Decimal("1200000000"),
        missing_reason=None,
        correction_reason="Corrected after checking the source table.",
        actor_id="analyst-02",
        created_at=NOW + timedelta(seconds=2),
    )
    with pytest.raises(ValueError, match="cannot predate its observation revision"):
        validate_revision(
            candidate,
            revision,
            checked_at=NOW + timedelta(seconds=1),
        )

    invalid_revision = revision.model_dump()
    invalid_revision["created_at"] = before_submission
    revision_predates_candidate = ObservationRevision.model_validate(invalid_revision)
    with pytest.raises(ValueError, match="revision cannot predate its observation candidate"):
        validate_revision(
            candidate,
            revision_predates_candidate,
            checked_at=NOW,
        )

    early_revision_report = ValidationReport(
        candidate_id=candidate.id,
        observation_revision_id=revision.id,
        checked_at=NOW + timedelta(seconds=1),
        ruleset_version="test",
    )
    with pytest.raises(
        ReviewTransitionError,
        match="report cannot predate its observation revision",
    ):
        submit_for_review(
            candidate,
            early_revision_report,
            actor_id="validator-03",
            decided_at=NOW + timedelta(seconds=2),
            revision=revision,
        )


def test_timezone_naive_revision_validation_and_review_timestamps_are_rejected() -> None:
    candidate = make_candidate()
    naive_timestamp = datetime(2026, 12, 7, 12, 0)

    with pytest.raises(RevisionTransitionError, match="include a timezone"):
        create_observation_revision(
            candidate,
            value=Decimal("1200000000"),
            missing_reason=None,
            correction_reason="Corrected after checking the source table.",
            actor_id="analyst-02",
            created_at=naive_timestamp,
        )

    with pytest.raises(ValueError, match="checked_at must include a timezone"):
        validate_candidate(candidate, checked_at=naive_timestamp)

    report = validate_candidate(candidate, checked_at=NOW)
    with pytest.raises(ReviewTransitionError, match="timestamp must include a timezone"):
        submit_for_review(
            candidate,
            report,
            actor_id="validator-02",
            decided_at=naive_timestamp,
        )

    validation = submit_for_review(
        candidate,
        report,
        actor_id="validator-02",
        decided_at=NOW,
    )
    with pytest.raises(ReviewTransitionError, match="Final review timestamp must include a timezone"):
        decide_review(
            candidate,
            report,
            reviewer_id="reviewer-03",
            validation=validation,
            decision=ReviewStatus.APPROVED,
            decided_at=naive_timestamp,
        )


def test_final_review_revalidates_revision_validator_independence_and_chronology() -> None:
    candidate = make_candidate()
    revision = create_observation_revision(
        candidate,
        value=Decimal("1200000000"),
        missing_reason=None,
        correction_reason="Corrected after checking the source table.",
        actor_id="analyst-02",
        created_at=NOW,
    )
    report = validate_revision(candidate, revision, checked_at=NOW)

    forged_validator = ReviewOutcome(
        candidate_id=candidate.id,
        status=ReviewStatus.VALIDATED,
        observation_revision_id=revision.id,
        validated_by=revision.created_by,
        validated_at=NOW,
        validation_report_id=report.id,
    )
    with pytest.raises(ReviewTransitionError, match="correction author cannot validate"):
        decide_review(
            candidate,
            report,
            reviewer_id="reviewer-04",
            validation=forged_validator,
            decision=ReviewStatus.APPROVED,
            decided_at=NOW,
            revision=revision,
        )

    early_validation = ReviewOutcome(
        candidate_id=candidate.id,
        status=ReviewStatus.VALIDATED,
        observation_revision_id=revision.id,
        validated_by="validator-03",
        validated_at=NOW - timedelta(seconds=1),
        validation_report_id=report.id,
    )
    with pytest.raises(ReviewTransitionError, match="cannot predate its validation report"):
        decide_review(
            candidate,
            report,
            reviewer_id="reviewer-04",
            validation=early_validation,
            decision=ReviewStatus.APPROVED,
            decided_at=NOW,
            revision=revision,
        )


def test_correction_revision_cannot_predate_revision_it_supersedes() -> None:
    candidate = make_candidate()
    revision = create_observation_revision(
        candidate,
        value=Decimal("1200000000"),
        missing_reason=None,
        correction_reason="Corrected after checking the source table.",
        actor_id="analyst-02",
        created_at=NOW,
    )

    with pytest.raises(RevisionTransitionError, match="cannot predate"):
        create_observation_revision(
            candidate,
            value=Decimal("1180000000"),
            missing_reason=None,
            correction_reason="Follow-up correction.",
            actor_id="analyst-03",
            created_at=datetime(2026, 12, 6, 12, 0, tzinfo=UTC),
            current_revision=revision,
        )


def test_correction_revision_cannot_predate_extraction_candidate() -> None:
    candidate = make_candidate()

    with pytest.raises(RevisionTransitionError, match="cannot predate its extraction candidate"):
        create_observation_revision(
            candidate,
            value=Decimal("1200000000"),
            missing_reason=None,
            correction_reason="Corrected after checking the source table.",
            actor_id="analyst-02",
            created_at=datetime(2026, 12, 6, 12, 0, tzinfo=UTC),
        )
