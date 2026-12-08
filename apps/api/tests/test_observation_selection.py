from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from app.domains.governance.models import ReviewStatus
from app.domains.governance.review import decide_review, submit_for_review
from app.domains.governance.validation import validate_candidate
from app.domains.governance.valuation_lineage import build_approved_observation_lineage
from app.domains.governance.observation_selection import (
    ObservationSelectionError,
    select_point_in_time_observations,
)
from test_valuation_lineage import make_candidate


AVAILABLE = datetime(2026, 6, 30, 12, 0, tzinfo=UTC)
AS_OF = datetime(2026, 7, 1, 0, 0, tzinfo=UTC)


def make_lineage(*, concept="REVENUE", period_end=date(2025, 12, 31), issuer="TBL"):
    candidate = make_candidate()
    candidate = candidate.model_copy(
        update={
            "issuer_code": issuer,
            "concept_code": concept,
            "period_end": period_end,
            "submitted_at": datetime(2026, 1, 2, tzinfo=UTC),
            "source": candidate.source.model_copy(
                update={"retrieved_at": AVAILABLE, "publication_date": date(2026, 3, 1)}
            ),
        }
    )
    report = validate_candidate(candidate, checked_at=AVAILABLE)
    validation = submit_for_review(
        candidate, report, actor_id="validator-02", decided_at=AVAILABLE
    )
    approval = decide_review(
        candidate,
        report,
        reviewer_id="reviewer-03",
        validation=validation,
        decision=ReviewStatus.APPROVED,
        decided_at=AVAILABLE,
    )
    return build_approved_observation_lineage(candidate, report, validation, approval)


def test_selects_latest_period_available_and_approved_at_valuation_time():
    older = make_lineage(period_end=date(2024, 12, 31))
    newer = make_lineage(period_end=date(2025, 12, 31))

    result = select_point_in_time_observations(
        [older, newer], issuer_code="TBL", concept_codes=["REVENUE"], as_of=AS_OF
    )

    assert result == (newer,)


def test_excludes_future_period_and_future_approval():
    eligible = make_lineage(period_end=date(2025, 12, 31))
    future_period = eligible.model_copy(update={"period_end": date(2026, 12, 31)})
    future_approval = eligible.model_copy(
        update={"approved_at": datetime(2026, 7, 2, tzinfo=UTC)}
    )

    result = select_point_in_time_observations(
        [future_period, future_approval, eligible],
        issuer_code="TBL",
        concept_codes=["REVENUE"],
        as_of=AS_OF,
    )

    assert result == (eligible,)


def test_excludes_source_not_yet_retrieved_or_published():
    eligible = make_lineage()
    not_retrieved = eligible.model_copy(
        update={"source_retrieved_at": datetime(2026, 7, 2, tzinfo=UTC)}
    )
    not_published = eligible.model_copy(
        update={"source_published_at": date(2026, 7, 2)}
    )

    result = select_point_in_time_observations(
        [not_retrieved, not_published, eligible],
        issuer_code="TBL",
        concept_codes=["REVENUE"],
        as_of=AS_OF,
    )

    assert result == (eligible,)


def test_excludes_observation_not_yet_validated():
    eligible = make_lineage()
    not_validated = eligible.model_copy(
        update={"validated_at": datetime(2026, 7, 2, tzinfo=UTC)}
    )

    result = select_point_in_time_observations(
        [not_validated, eligible],
        issuer_code="TBL",
        concept_codes=["REVENUE"],
        as_of=AS_OF,
    )

    assert result == (eligible,)


def test_rejects_ambiguous_latest_period_instead_of_choosing_arbitrarily():
    first = make_lineage()
    second = first.model_copy(update={"candidate_id": uuid4()})

    with pytest.raises(ObservationSelectionError, match="Ambiguous approved observations"):
        select_point_in_time_observations(
            [first, second], issuer_code="TBL", concept_codes=["REVENUE"], as_of=AS_OF
        )


def test_returns_concepts_in_stable_order_and_omits_missing_concepts():
    revenue = make_lineage(concept="REVENUE")
    assets = make_lineage(concept="TOTAL_ASSETS")

    result = select_point_in_time_observations(
        [revenue, assets],
        issuer_code="TBL",
        concept_codes=["REVENUE", "TOTAL_ASSETS", "EBITDA"],
        as_of=AS_OF,
    )

    assert [item.concept_code for item in result] == ["REVENUE", "TOTAL_ASSETS"]


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"issuer_code": " ", "concept_codes": ["REVENUE"]}, "issuer_code is required"),
        ({"issuer_code": "TBL", "concept_codes": []}, "At least one concept_code"),
        ({"issuer_code": "TBL", "concept_codes": ["REVENUE", "REVENUE"]}, "duplicates"),
    ],
)
def test_rejects_invalid_selection_arguments(kwargs, message):
    with pytest.raises(ObservationSelectionError, match=message):
        select_point_in_time_observations([], as_of=AS_OF, **kwargs)


def test_requires_timezone_aware_valuation_timestamp():
    with pytest.raises(ObservationSelectionError, match="timezone"):
        select_point_in_time_observations(
            [], issuer_code="TBL", concept_codes=["REVENUE"],
            as_of=datetime(2026, 7, 1),
        )
