from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from app.application.issuer_reports.validation import (
    RULESET_VERSION,
    validate_candidate,
)
from app.domains.governance.issuer_report import (
    ConsolidationScope,
    IssuerReport,
    ReportPeriodType,
)
from app.domains.governance.models import (
    IssueSeverity,
    ObservationCandidate,
    SourceReference,
)

NOW = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)


@pytest.fixture
def report():
    return IssuerReport(
        issuer_code="TEST",
        title="Annual report 2025",
        period_type=ReportPeriodType.ANNUAL,
        period_start=date(2025, 1, 1),
        period_end=date(2025, 12, 31),
        consolidation_scope=ConsolidationScope.UNKNOWN,
        reporting_currency="TZS",
        registered_by="analyst",
        registered_at=NOW,
    )


@pytest.fixture
def candidate():
    return ObservationCandidate(
        concept_code="REVENUE",
        issuer_code="TEST",
        period_start=date(2025, 1, 1),
        period_end=date(2025, 12, 31),
        value=Decimal("0"),
        currency_code="TZS",
        unit="currency",
        scale="millions",
        reported_label="Revenue",
        source=SourceReference(
            source_name="Issuer",
            evidence_artifact_id=uuid4(),
            document_title="Annual report 2025",
            retrieved_at=NOW - timedelta(days=1),
            locator="p. 18",
            document_sha256="a" * 64,
        ),
        submitted_by="analyst",
        submitted_at=NOW - timedelta(hours=1),
    )


def codes(result):
    return {issue.rule_code for issue in result.issues}


def test_clean_candidate_passes_without_changing_zero(report, candidate):
    result = validate_candidate(report, candidate, checked_at=NOW)
    assert result.issues == ()
    assert result.ruleset_version == RULESET_VERSION
    assert candidate.value == Decimal("0")


def test_issuer_period_and_currency_mismatches_are_errors(report, candidate):
    bad = candidate.model_copy(
        update={
            "issuer_code": "OTHER",
            "period_end": date(2026, 1, 1),
            "currency_code": "USD",
        }
    )
    result = validate_candidate(report, bad, checked_at=NOW)
    assert codes(result) == {
        "issuer.mismatch",
        "period.after_report",
        "currency.mismatch",
    }
    assert all(issue.severity is IssueSeverity.ERROR for issue in result.issues)


def test_prior_year_comparative_period_is_not_rejected(report, candidate):
    comparative = candidate.model_copy(
        update={
            "period_start": date(2024, 1, 1),
            "period_end": date(2024, 12, 31),
        }
    )
    result = validate_candidate(report, comparative, checked_at=NOW)
    assert "period.after_report" not in codes(result)


def test_missing_value_is_warning_not_approval_or_error(report, candidate):
    missing = candidate.model_copy(
        update={"value": None, "missing_reason": "Not disclosed"}
    )
    result = validate_candidate(report, missing, checked_at=NOW)
    assert codes(result) == {"value.not_reported"}
    assert result.issues[0].severity is IssueSeverity.WARNING


def test_duplicate_observation_is_an_error(report, candidate):
    prior = candidate.model_copy(update={"id": uuid4(), "value": Decimal("1200")})
    result = validate_candidate(
        report, candidate, checked_at=NOW, existing_candidates=[prior]
    )
    assert "observation.duplicate" in codes(result)


def test_missing_evidence_provenance_is_an_error(report, candidate):
    weak_source = candidate.source.model_copy(
        update={"evidence_artifact_id": None, "document_sha256": None}
    )
    weak = candidate.model_copy(update={"source": weak_source})
    result = validate_candidate(report, weak, checked_at=NOW)
    assert codes(result) == {
        "provenance.evidence_missing",
        "provenance.hash_missing",
    }


def test_future_submission_timestamp_is_an_error(report, candidate):
    future = candidate.model_copy(update={"submitted_at": NOW + timedelta(minutes=1)})
    result = validate_candidate(report, future, checked_at=NOW)
    assert "timestamp.submission_in_future" in codes(result)


def test_validation_requires_timezone_aware_timestamp(report, candidate):
    with pytest.raises(ValueError, match="timezone"):
        validate_candidate(report, candidate, checked_at=datetime(2026, 12, 8, 9, 0))


def test_validation_is_pure_and_never_marks_candidate_approved(report, candidate):
    before = candidate.model_dump()
    validate_candidate(report, candidate, checked_at=NOW)
    assert candidate.model_dump() == before
    assert not hasattr(candidate, "status")
    assert not hasattr(candidate, "approved_by")
