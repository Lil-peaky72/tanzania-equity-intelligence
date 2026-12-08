from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.domains.governance.models import ObservationCandidate, SourceReference
from app.domains.governance.restatements import (
    IssuerRestatement,
    PointInTimeSelectionError,
    select_observation_as_of,
)

D = Decimal
PUBLISHED = date(2025, 3, 1)
APPROVED = datetime(2025, 3, 3, 12, tzinfo=UTC)


def candidate() -> ObservationCandidate:
    return ObservationCandidate(
        concept_code="REVENUE",
        issuer_code="TBL",
        period_start=date(2024, 1, 1),
        period_end=date(2024, 12, 31),
        value=D("1000"),
        currency_code="TZS",
        unit="currency",
        scale="millions",
        reported_label="Revenue",
        source=SourceReference(
            source_name="Issuer",
            document_title="Annual report 2024",
            publication_date=PUBLISHED,
            retrieved_at=APPROVED,
            locator="page 80, income statement",
        ),
        submitted_by="analyst-a",
        submitted_at=APPROVED,
    )


def restatement(base: ObservationCandidate, *, number: int = 1, value: str = "950",
                published: date = date(2025, 6, 1), approved: datetime = datetime(2025, 6, 3, 12, tzinfo=UTC),
                supersedes=None) -> IssuerRestatement:
    return IssuerRestatement(
        candidate_id=base.id,
        restatement_number=number,
        value=D(value),
        source=SourceReference(
            source_name="Issuer",
            document_title="Restated annual report",
            publication_date=published,
            retrieved_at=approved,
            locator="page 80, restated income statement",
        ),
        published_at=published,
        approved_at=approved,
        approved_by="independent-reviewer",
        reason="Issuer published a restated comparative figure",
        supersedes_restatement_id=supersedes,
    )


def test_as_of_before_restatement_keeps_original_reported_value() -> None:
    original = candidate()
    revised = restatement(original)
    result = select_observation_as_of(
        original, original_approved_at=APPROVED, as_of_date=date(2025, 5, 31),
        restatements=(revised,),
    )
    assert result.value == D("1000")
    assert result.version_kind == "original_reported"
    assert result.restatement_id is None


def test_as_of_after_restatement_selects_published_approved_value() -> None:
    original = candidate()
    revised = restatement(original)
    result = select_observation_as_of(
        original, original_approved_at=APPROVED, as_of_date=date(2025, 6, 4),
        restatements=(revised,),
    )
    assert result.value == D("950")
    assert result.version_kind == "issuer_restatement"
    assert result.restatement_id == revised.id


def test_restatement_not_available_until_both_published_and_approved() -> None:
    original = candidate()
    revised = restatement(original, approved=datetime(2025, 6, 10, 12, tzinfo=UTC))
    result = select_observation_as_of(
        original, original_approved_at=APPROVED, as_of_date=date(2025, 6, 5),
        restatements=(revised,),
    )
    assert result.value == D("1000")


def test_restatement_chain_selects_latest_version() -> None:
    original = candidate()
    first = restatement(original)
    second = restatement(
        original, number=2, value="925", published=date(2025, 8, 1),
        approved=datetime(2025, 8, 2, 12, tzinfo=UTC), supersedes=first.id,
    )
    result = select_observation_as_of(
        original, original_approved_at=APPROVED, as_of_date=date(2025, 8, 3),
        restatements=(first, second),
    )
    assert result.value == D("925")
    assert result.restatement_id == second.id


def test_restatement_rejects_unlinked_second_revision() -> None:
    original = candidate()
    first = restatement(original)
    second = restatement(
        original, number=2, value="925", published=date(2025, 8, 1),
        approved=datetime(2025, 8, 2, 12, tzinfo=UTC), supersedes=uuid4(),
    )
    with pytest.raises(PointInTimeSelectionError, match="chain"):
        select_observation_as_of(
            original, original_approved_at=APPROVED, as_of_date=date(2025, 8, 3),
            restatements=(first, second),
        )


def test_restatement_must_match_source_publication_date() -> None:
    original = candidate()
    item = restatement(original)
    with pytest.raises(ValidationError, match="publication date"):
        IssuerRestatement(
            **{**item.model_dump(), "published_at": date(2025, 6, 2)}
        )


def test_original_cannot_be_used_before_its_approval_date() -> None:
    with pytest.raises(PointInTimeSelectionError, match="not approved"):
        select_observation_as_of(
            candidate(), original_approved_at=APPROVED, as_of_date=date(2025, 3, 2)
        )


def test_restatement_from_another_candidate_is_rejected() -> None:
    original = candidate()
    other = restatement(candidate())
    with pytest.raises(PointInTimeSelectionError, match="different candidate"):
        select_observation_as_of(
            original, original_approved_at=APPROVED, as_of_date=date(2025, 7, 1),
            restatements=(other,),
        )


def test_restatement_requires_a_value_or_missing_reason() -> None:
    original = candidate()
    item = restatement(original)
    with pytest.raises(ValidationError, match="missing_reason"):
        IssuerRestatement(**{**item.model_dump(), "value": None})


def test_history_rejects_non_issuer_restatement_records() -> None:
    with pytest.raises(PointInTimeSelectionError, match="only issuer restatement"):
        select_observation_as_of(
            candidate(), original_approved_at=APPROVED, as_of_date=date(2025, 7, 1),
            restatements=(object(),),  # type: ignore[arg-type]
        )


def test_restatement_submitter_cannot_approve_their_own_restatement() -> None:
    original = candidate()
    submitted_by_approver = restatement(original).model_copy(
        update={"approved_by": original.submitted_by}
    )
    with pytest.raises(PointInTimeSelectionError, match="independently approved"):
        select_observation_as_of(
            original, original_approved_at=APPROVED, as_of_date=date(2025, 7, 1),
            restatements=(submitted_by_approver,),
        )


def test_restatement_cannot_be_approved_before_source_retrieval() -> None:
    original = candidate()
    item = restatement(original).model_copy(
        update={"approved_at": datetime(2025, 6, 2, 12, tzinfo=UTC)}
    )
    with pytest.raises(PointInTimeSelectionError, match="before its source is retrieved"):
        select_observation_as_of(
            original, original_approved_at=APPROVED, as_of_date=date(2025, 7, 1),
            restatements=(item,),
        )


def test_original_observation_cannot_be_approved_before_source_retrieval() -> None:
    with pytest.raises(PointInTimeSelectionError, match="before its source is retrieved"):
        select_observation_as_of(
            candidate(),
            original_approved_at=datetime(2025, 3, 3, 11, tzinfo=UTC),
            as_of_date=date(2025, 3, 4),
        )


def test_original_observation_cannot_be_approved_before_submission() -> None:
    original = candidate().model_copy(
        update={"submitted_at": datetime(2025, 3, 3, 13, tzinfo=UTC)}
    )
    with pytest.raises(PointInTimeSelectionError, match="before it is submitted"):
        select_observation_as_of(
            original, original_approved_at=APPROVED, as_of_date=date(2025, 3, 4)
        )


@pytest.mark.parametrize("bad_value", [D("NaN"), D("Infinity"), D("-Infinity")])
def test_restatement_rejects_non_finite_values(bad_value: Decimal) -> None:
    original = candidate()
    item = restatement(original)
    with pytest.raises(ValidationError, match="finite"):
        IssuerRestatement(**{**item.model_dump(), "value": bad_value})
