from decimal import Decimal

import pytest

from app.domains.quantitative_finance.academic_statistics import (
    calculate_descriptive_statistics,
    calculate_pearson_correlation,
    calculate_simple_linear_regression,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal


def test_descriptive_statistics_even_sample_and_sample_dispersion():
    result = calculate_descriptive_statistics((D("1"), D("2"), D("3"), D("4")))
    assert result.count == 4
    assert result.mean == D("2.5")
    assert result.median == D("2.5")
    assert result.minimum == D("1")
    assert result.maximum == D("4")
    assert result.range == D("3")
    assert result.population_variance == D("1.25")
    assert result.sample_variance == D("1.666666666666666666666666667")
    assert result.sample_standard_deviation is not None


def test_descriptive_statistics_odd_sample_and_single_observation():
    result = calculate_descriptive_statistics((D("-2"), D("0"), D("8")))
    assert result.median == D("0")
    one = calculate_descriptive_statistics((D("7"),))
    assert one.population_variance == D("0")
    assert one.sample_variance is None
    assert one.sample_standard_deviation is None


def test_pearson_correlation_perfect_positive_and_negative():
    positive = calculate_pearson_correlation(
        (D("1"), D("2"), D("3")), (D("2"), D("4"), D("6"))
    )
    negative = calculate_pearson_correlation(
        (D("1"), D("2"), D("3")), (D("6"), D("4"), D("2"))
    )
    assert positive.correlation_coefficient == D("1")
    assert negative.correlation_coefficient == D("-1")
    assert positive.covariance == D("2")


def test_pearson_correlation_rejects_constant_series():
    with pytest.raises(CalculationInputError, match="zero variance"):
        calculate_pearson_correlation(
            (D("1"), D("1")), (D("2"), D("3"))
        )


def test_simple_regression_recovers_exact_line():
    result = calculate_simple_linear_regression(
        (D("1"), D("2"), D("3"), D("4")),
        (D("3"), D("5"), D("7"), D("9")),
    )
    assert result.intercept == D("1")
    assert result.slope == D("2")
    assert result.r_squared == D("1")
    assert result.residual_sum_of_squares == D("0")
    assert result.residual_standard_error == D("0")
    assert result.fitted_values == (D("3"), D("5"), D("7"), D("9"))


def test_simple_regression_with_noise_reports_residuals_and_r_squared():
    result = calculate_simple_linear_regression(
        (D("1"), D("2"), D("3")),
        (D("2"), D("3"), D("5")),
    )
    assert result.observation_count == 3
    assert result.r_squared is not None
    assert D("0") < result.r_squared < D("1")
    assert abs(sum(result.residuals, D("0"))) < D("1e-24")
    assert result.residual_standard_error is not None


def test_simple_regression_two_points_has_no_residual_standard_error():
    result = calculate_simple_linear_regression(
        (D("1"), D("2")), (D("3"), D("5"))
    )
    assert result.slope == D("2")
    assert result.r_squared == D("1")
    assert result.residual_standard_error is None


def test_simple_regression_constant_dependent_variable_has_undefined_r_squared():
    result = calculate_simple_linear_regression(
        (D("1"), D("2"), D("3")), (D("5"), D("5"), D("5"))
    )
    assert result.r_squared is None
    assert result.correlation_coefficient is None


@pytest.mark.parametrize(
    "x, y",
    [
        ((D("1"),), (D("2"),)),
        ((D("1"), D("2")), (D("3"),)),
        ((D("1"), D("NaN")), (D("2"), D("3"))),
        ((D("1"), D("Infinity")), (D("2"), D("3"))),
    ],
)
def test_paired_statistics_reject_invalid_or_mismatched_observations(x, y):
    with pytest.raises(CalculationInputError):
        calculate_pearson_correlation(x, y)


def test_regression_rejects_zero_variance_independent_variable():
    with pytest.raises(CalculationInputError, match="non-zero variance"):
        calculate_simple_linear_regression(
            (D("2"), D("2"), D("2")), (D("1"), D("2"), D("3"))
        )


def test_descriptive_statistics_rejects_non_decimal_values():
    with pytest.raises(CalculationInputError, match="Decimal"):
        calculate_descriptive_statistics((1, 2, 3))
