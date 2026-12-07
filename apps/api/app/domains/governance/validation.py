from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from .models import (
    IssueSeverity,
    ObservationCandidate,
    ValidationIssue,
    ValidationReport,
)

RULESET_VERSION = "1.0.0"


def validate_candidate(
    candidate: ObservationCandidate,
    *,
    checked_at: datetime | None = None,
) -> ValidationReport:
    """Run deterministic structural checks; warnings never rewrite source values."""
    issues: list[ValidationIssue] = []

    if candidate.value is not None and not candidate.value.is_finite():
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

    if candidate.value == Decimal("0"):
        issues.append(
            ValidationIssue(
                rule_code="value.zero_review",
                severity=IssueSeverity.INFO,
                message="Zero is retained as reported; confirm it is not a missing-value placeholder.",
            )
        )

    return ValidationReport(
        candidate_id=candidate.id,
        checked_at=checked_at or datetime.now(UTC),
        ruleset_version=RULESET_VERSION,
        issues=tuple(issues),
    )


def validation_report_id(report: ValidationReport) -> UUID:
    """Stable identity is intentionally not inferred from report contents."""
    return report.candidate_id
