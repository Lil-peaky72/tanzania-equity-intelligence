"""Independent Markowitz minimum-variance and efficient-frontier benchmarks."""
from decimal import Decimal, localcontext

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.portfolio_covariance import covariance_matrix_from_values
from app.domains.quantitative_finance.portfolio_optimization import (
    calculate_efficient_frontier,
    calculate_global_minimum_variance_portfolio,
)

D = Decimal


def _two_asset_covariance():
    # Variances 4% and 9%; covariance 1%.
    return covariance_matrix_from_values(
        ("A", "B"),
        (
            (D("0.04"), D("0.01")),
            (D("0.01"), D("0.09")),
        ),
    )


def test_global_minimum_variance_weights_against_closed_form_solution():
    covariance = _two_asset_covariance()
    result = calculate_global_minimum_variance_portfolio(
        expected_returns={"A": D("0.08"), "B": D("0.12")},
        covariance_matrix=covariance,
    )
    with localcontext() as ctx:
        ctx.prec = 45
        denominator = D("0.04") + D("0.09") - D("2") * D("0.01")
        expected_a = (D("0.09") - D("0.01")) / denominator
        expected_b = (D("0.04") - D("0.01")) / denominator
        expected_variance = (
            D("0.04") * D("0.09") - D("0.01") ** 2
        ) / denominator
        expected_return = expected_a * D("0.08") + expected_b * D("0.12")

        weights = dict(result.weights)
        assert abs(weights["A"] - expected_a) < D("1e-40")
        assert abs(weights["B"] - expected_b) < D("1e-40")
        assert abs(result.variance - expected_variance) < D("1e-40")
        assert abs(result.expected_return - expected_return) < D("1e-40")
        assert abs(result.standard_deviation - expected_variance.sqrt()) < D("1e-40")
        assert abs(sum(weights.values(), D("0")) - D("1")) < D("1e-40")


def test_efficient_frontier_target_weights_and_variances_against_two_asset_equations():
    result = calculate_efficient_frontier(
        expected_returns={"A": D("0.08"), "B": D("0.12")},
        covariance_matrix=_two_asset_covariance(),
        target_returns=(D("0.09"), D("0.10"), D("0.11")),
    )
    assert len(result.points) == 3

    expected = (
        (D("0.09"), D("0.75"), D("0.25"), D("0.031875")),
        (D("0.10"), D("0.50"), D("0.50"), D("0.0375")),
        (D("0.11"), D("0.25"), D("0.75"), D("0.056875")),
    )
    for point, (target, expected_a, expected_b, variance) in zip(
        result.points, expected, strict=True
    ):
        weights = dict(point.weights)
        assert point.target_return == target
        assert abs(point.expected_return - target) < D("1e-40")
        assert abs(weights["A"] - expected_a) < D("1e-40")
        assert abs(weights["B"] - expected_b) < D("1e-40")
        assert abs(point.variance - variance) < D("1e-40")


def test_optimizer_rejects_non_psd_covariance_without_silent_repair():
    invalid = covariance_matrix_from_values(
        ("A", "B"),
        (
            (D("0.01"), D("0.02")),
            (D("0.02"), D("0.01")),
        ),
    )
    assert invalid.is_positive_semidefinite is False
    with pytest.raises(CalculationInputError, match="not positive semidefinite"):
        calculate_global_minimum_variance_portfolio(
            expected_returns={"A": D("0.08"), "B": D("0.12")},
            covariance_matrix=invalid,
        )


def test_optimizer_rejects_singular_kkt_and_infeasible_equal_mean_target():
    singular = covariance_matrix_from_values(
        ("A", "B"),
        (
            (D("0.04"), D("0.04")),
            (D("0.04"), D("0.04")),
        ),
    )
    with pytest.raises(CalculationInputError, match="singular"):
        calculate_global_minimum_variance_portfolio(
            expected_returns={"A": D("0.08"), "B": D("0.12")},
            covariance_matrix=singular,
        )

    with pytest.raises(CalculationInputError, match="infeasible"):
        calculate_efficient_frontier(
            expected_returns={"A": D("0.08"), "B": D("0.08")},
            covariance_matrix=_two_asset_covariance(),
            target_returns=(D("0.09"),),
        )
