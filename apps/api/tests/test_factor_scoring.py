from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.domains.factor_scoring import (
    FactorDefinition,
    FactorDirection,
    FactorObservation,
    score_factor_cross_section,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal
AS_OF = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)


def obs(issuer: str, value: str | None, *, observed: date = date(2026, 11, 30)):
    if value is None:
        return FactorObservation(
            issuer_code=issuer,
            factor_code="VALUE_PE",
            value=None,
            missing_reason="Not disclosed in the available approved dataset",
        )
    return FactorObservation(
        issuer_code=issuer,
        factor_code="VALUE_PE",
        value=D(value),
        observation_date=observed,
        available_at=datetime(2026, 11, 30, 16, tzinfo=timezone.utc),
        source_reference=f"approved-observation:{issuer}:VALUE_PE",
    )


def test_higher_is_better_ranks_values_and_assigns_average_ranks_to_ties():
    result = score_factor_cross_section(
        universe=("AAA", "BBB", "CCC", "DDD"),
        observations=(obs("AAA", "10"), obs("BBB", "20"), obs("CCC", "20"), obs("DDD", "40")),
        definition=FactorDefinition("VALUE_PE", FactorDirection.HIGHER_IS_BETTER),
        as_of=AS_OF,
    )
    assert [item.issuer_code for item in result.scores] == ["DDD", "BBB", "CCC", "AAA"]
    assert result.scores[0].percentile_score == D("1")
    assert result.scores[1].average_rank == D("2.5")
    assert result.scores[1].percentile_score == D("0.5")
    assert result.scores[-1].percentile_score == D("0")
    assert result.coverage_ratio == D("1")


def test_lower_is_better_reverses_percentile_orientation():
    result = score_factor_cross_section(
        universe=("A", "B", "C"),
        observations=(obs("A", "8"), obs("B", "4"), obs("C", "2")),
        definition=FactorDefinition("VALUE_PE", FactorDirection.LOWER_IS_BETTER),
        as_of=AS_OF,
    )
    assert [item.issuer_code for item in result.scores] == ["C", "B", "A"]
    assert result.scores[0].percentile_score == D("1")


def test_missing_observation_is_explicit_and_coverage_is_reported():
    result = score_factor_cross_section(
        universe=("A", "B", "C"),
        observations=(obs("A", "1"), obs("B", "2"), obs("C", None)),
        definition=FactorDefinition(
            "VALUE_PE", FactorDirection.LOWER_IS_BETTER,
            minimum_coverage=D("0.66"),
        ),
        as_of=AS_OF,
    )
    assert result.universe_count == 3
    assert result.scored_issuer_count == 2
    assert result.coverage_ratio == D("2") / D("3")
    assert result.missing_issuer_reasons == ((
        "C", "Not disclosed in the available approved dataset"
    ),)


def test_duplicate_or_unreported_universe_members_fail_closed():
    definition = FactorDefinition("VALUE_PE", FactorDirection.LOWER_IS_BETTER)
    with pytest.raises(CalculationInputError, match="Duplicate"):
        score_factor_cross_section(
            universe=("A", "B"),
            observations=(obs("A", "1"), obs("A", "2")),
            definition=definition,
            as_of=AS_OF,
        )
    with pytest.raises(CalculationInputError, match="explicit value"):
        score_factor_cross_section(
            universe=("A", "B"),
            observations=(obs("A", "1"),),
            definition=definition,
            as_of=AS_OF,
        )


def test_future_and_not_yet_available_observations_are_rejected():
    definition = FactorDefinition("VALUE_PE", FactorDirection.LOWER_IS_BETTER)
    future = obs("A", "1", observed=date(2026, 12, 2))
    with pytest.raises(CalculationInputError, match="Future observation"):
        score_factor_cross_section(
            universe=("A", "B"),
            observations=(future, obs("B", "2")),
            definition=definition,
            as_of=AS_OF,
        )

    late = FactorObservation(
        issuer_code="A",
        factor_code="VALUE_PE",
        value=D("1"),
        observation_date=date(2026, 11, 30),
        available_at=datetime(2026, 12, 2, tzinfo=timezone.utc),
        source_reference="source:A",
    )
    with pytest.raises(CalculationInputError, match="unavailable at as_of"):
        score_factor_cross_section(
            universe=("A", "B"),
            observations=(late, obs("B", "2")),
            definition=definition,
            as_of=AS_OF,
        )


def test_stale_observation_and_insufficient_coverage_are_rejected():
    definition = FactorDefinition(
        "VALUE_PE", FactorDirection.LOWER_IS_BETTER, max_observation_age_days=10
    )
    old = obs("A", "1", observed=date(2026, 11, 1))
    with pytest.raises(CalculationInputError, match="Stale"):
        score_factor_cross_section(
            universe=("A", "B"),
            observations=(old, obs("B", "2")),
            definition=definition,
            as_of=AS_OF,
        )
    with pytest.raises(CalculationInputError, match="coverage"):
        score_factor_cross_section(
            universe=("A", "B", "C", "D"),
            observations=(obs("A", "1"), obs("B", "2"), obs("C", None), obs("D", None)),
            definition=FactorDefinition(
                "VALUE_PE", FactorDirection.LOWER_IS_BETTER,
                minimum_coverage=D("0.75"),
            ),
            as_of=AS_OF,
        )


def test_non_finite_values_and_naive_timestamps_are_rejected():
    with pytest.raises(CalculationInputError, match="finite"):
        obs("A", "NaN")
    naive = FactorObservation(
        issuer_code="A",
        factor_code="VALUE_PE",
        value=D("1"),
        observation_date=date(2026, 11, 30),
        available_at=datetime(2026, 11, 30, 16),
        source_reference="source:A",
    )
    with pytest.raises(CalculationInputError, match="timezone-aware"):
        score_factor_cross_section(
            universe=("A", "B"),
            observations=(naive, obs("B", "2")),
            definition=FactorDefinition("VALUE_PE", FactorDirection.LOWER_IS_BETTER),
            as_of=AS_OF,
        )
