from datetime import date
from decimal import Decimal

import pytest

from app.domains.quantitative_finance import (
    AssetReturnSeries,
    CovarianceAlignment,
    ReturnObservation,
    calculate_correlation_matrix,
    calculate_covariance_matrix,
    covariance_matrix_from_values,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal


def series(asset_id: str, values: tuple[Decimal | None, ...]) -> AssetReturnSeries:
    observations = tuple(
        ReturnObservation(date(2025, 1, index + 1), value)
        for index, value in enumerate(values)
    )
    return AssetReturnSeries(asset_id=asset_id, observations=observations)


def test_covariance_and_correlation_match_independent_sample_examples() -> None:
    result = calculate_covariance_matrix(
        (
            series("A", (D("0.1"), D("0.2"), D("0.3"))),
            series("B", (D("0.2"), D("0.4"), D("0.6"))),
        ),
        alignment=CovarianceAlignment.COMMON_DATES,
    )
    # Hand calculation: s_A^2=.02/2=.01, s_B^2=.08/2=.04,
    # and sample covariance .04/2=.02.
    assert result.values == ((D("0.01"), D("0.02")), (D("0.02"), D("0.04")))
    assert result.observation_counts == ((3, 3), (3, 3))
    assert result.aligned_dates[0][1] == (
        date(2025, 1, 1),
        date(2025, 1, 2),
        date(2025, 1, 3),
    )
    assert result.is_positive_semidefinite

    correlation = calculate_correlation_matrix(
        (
            series("A", (D("0.1"), D("0.2"), D("0.3"))),
            series("B", (D("0.2"), D("0.4"), D("0.6"))),
        ),
        alignment=CovarianceAlignment.COMMON_DATES,
    )
    assert correlation.values == ((D("1"), D("1")), (D("1"), D("1")))


def test_pairwise_alignment_uses_date_intersections_and_reports_counts() -> None:
    first, second, third = (
        date(2025, 1, 1),
        date(2025, 1, 2),
        date(2025, 1, 3),
    )
    result = calculate_covariance_matrix(
        (
            AssetReturnSeries(
                "A",
                (
                    ReturnObservation(first, D("0.1")),
                    ReturnObservation(second, D("0.2")),
                    ReturnObservation(third, D("0.3")),
                ),
            ),
            AssetReturnSeries(
                "B",
                (
                    ReturnObservation(first, D("0.2")),
                    ReturnObservation(third, D("0.6")),
                ),
            ),
        ),
        alignment=CovarianceAlignment.PAIRWISE,
    )
    # Pair observations are (.1,.2) and (.3,.6); sample covariance is .04.
    assert result.values[0][1] == D("0.04")
    assert result.observation_counts == ((3, 2), (2, 2))
    assert result.aligned_dates[0][1] == (first, third)
    assert result.alignment is CovarianceAlignment.PAIRWISE


def test_common_date_alignment_excludes_any_date_missing_an_asset_observation() -> None:
    result = calculate_covariance_matrix(
        (
            series("A", (D("0.1"), D("0.2"), D("0.3"))),
            series("B", (D("0.2"), None, D("0.6"))),
        ),
        alignment=CovarianceAlignment.COMMON_DATES,
    )
    assert result.observation_counts == ((2, 2), (2, 2))
    # The common pairs are (.1,.2) and (.3,.6), not a zero-filled middle period.
    assert result.values[0][1] == D("0.04")


def test_covariance_rejects_insufficient_aligned_observations() -> None:
    with pytest.raises(CalculationInputError, match="at least 2 observations"):
        calculate_covariance_matrix(
            (
                series("A", (D("0.1"), D("0.2"))),
                AssetReturnSeries(
                    "B",
                    (ReturnObservation(date(2025, 1, 2), D("0.4")),),
                ),
            )
        )


def test_zero_variance_correlation_reuses_existing_null_convention() -> None:
    result = calculate_correlation_matrix(
        (
            series("A", (D("0.1"), D("0.1"), D("0.1"))),
            series("B", (D("0.1"), D("0.2"), D("0.3"))),
        )
    )
    assert result.values[0][0] is None
    assert result.values[0][1] is None
    assert result.is_positive_semidefinite is None


def test_explicit_covariance_matrix_is_checked_not_repaired() -> None:
    result = covariance_matrix_from_values(
        ("A", "B"),
        ((D("1"), D("2")), (D("2"), D("1"))),
    )
    assert result.values == ((D("1"), D("2")), (D("2"), D("1")))
    assert not result.is_positive_semidefinite


def test_singular_covariance_is_valid_psd_but_asymmetry_and_negative_variance_are_not() -> None:
    singular = covariance_matrix_from_values(
        ("A", "B"),
        ((D("1"), D("1")), (D("1"), D("1"))),
    )
    assert singular.is_positive_semidefinite

    with pytest.raises(CalculationInputError, match="symmetric"):
        covariance_matrix_from_values(
            ("A", "B"),
            ((D("1"), D("0.2")), (D("0.1"), D("1"))),
        )
    with pytest.raises(CalculationInputError, match="diagonal"):
        covariance_matrix_from_values(("A",), ((D("-0.1"),),))


def test_asset_observations_with_duplicate_dates_are_rejected() -> None:
    duplicate = AssetReturnSeries(
        "A",
        (
            ReturnObservation(date(2025, 1, 1), D("0.1")),
            ReturnObservation(date(2025, 1, 1), D("0.2")),
        ),
    )
    with pytest.raises(CalculationInputError, match="duplicate observation date"):
        calculate_covariance_matrix((duplicate,))
