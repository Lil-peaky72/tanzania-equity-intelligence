"""Deterministic, non-approving validation for issuer observation candidates.

These checks flag structural/provenance conflicts; they do not decide whether
a reported financial figure is economically correct. A clean report is only
eligible for a separate human review step and never changes publication state.
"""
from datetime import datetime
from collections.abc import Sequence

from app.domains.governance.issuer_report import IssuerReport
from app.domains.governance.models import (
    IssueSeverity,
    ObservationCandidate,
    ValidationIssue,
    ValidationReport,
)

RULESET_VERSION = "issuer-candidate-structural-v1"


def validate_candidate(
    report: IssuerReport,
    candidate: ObservationCandidate,
    *,
    checked_at: datetime,
    existing_candidates: Sequence[ObservationCandidate] = (),
) -> ValidationReport:
    """Validate candidate/report consistency without mutating either record."""
    if checked_at.tzinfo is None or checked_at.utcoffset() is None:
        raise ValueError("checked_at must include a timezone")

    issues: list[ValidationIssue] = []

    def add(code: str, severity: IssueSeverity, message: str) -> None:
        issues.append(ValidationIssue(rule_code=code, severity=severity, message=message))

    if candidate.issuer_code != report.issuer_code:
        add(
            "issuer.mismatch",
            IssueSeverity.ERROR,
            "Candidate issuer does not match the registered report issuer.",
        )

    if candidate.period_end > report.period_end:
        add(
            "period.after_report",
            IssueSeverity.ERROR,
            "Candidate period ends after the registered report period.",
        )

    if (
        candidate.currency_code is not None
        and candidate.currency_code != report.reporting_currency
    ):
        add(
            "currency.mismatch",
            IssueSeverity.ERROR,
            "Candidate currency differs from the report reporting currency.",
        )

    if candidate.source.evidence_artifact_id is None:
        add(
            "provenance.evidence_missing",
            IssueSeverity.ERROR,
            "Issuer-report candidates must reference a registered evidence artifact.",
        )
    if candidate.source.document_sha256 is None:
        add(
            "provenance.hash_missing",
            IssueSeverity.ERROR,
            "Source evidence must have a recorded SHA-256 digest.",
        )

    if candidate.submitted_at > checked_at:
        add(
            "timestamp.submission_in_future",
            IssueSeverity.ERROR,
            "Candidate submission timestamp is later than the validation timestamp.",
        )

    if candidate.value is None:
        add(
            "value.not_reported",
            IssueSeverity.WARNING,
            "The source did not provide a numeric value; retain the documented missing reason.",
        )

    for prior in existing_candidates:
        if prior.id == candidate.id:
            continue
        same_observation = (
            prior.issuer_code == candidate.issuer_code
            and prior.concept_code == candidate.concept_code
            and prior.period_start == candidate.period_start
            and prior.period_end == candidate.period_end
        )
        if same_observation:
            add(
                "observation.duplicate",
                IssueSeverity.ERROR,
                "Another candidate already exists for this issuer, concept and period; resolve the competing record before review.",
            )
            break

    return ValidationReport(
        candidate_id=candidate.id,
        checked_at=checked_at,
        ruleset_version=RULESET_VERSION,
        issues=tuple(issues),
    )
