from decimal import Decimal, localcontext

import pytest

from app.domains.quantitative_finance import (
    calculate_efficient_frontier,
    calculate_global_minimum_variance_portfolio,
    calculate_minimum_variance_portfolio,
    covariance_matrix_from_values,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal


def identity_covariance():
    return covariance_matrix_from_values(
        ("A", "B"),
        ((D("1"), D("0")), (D("0"), D("1"))),
    )


def test_global_minimum_variance_portfolio_matches_closed_form_benchmark() -> None:
    result = calculate_global_minimum_variance_portfolio(
        expected_returns={"A": D("0.05"), "B": D("0.15")},
        covariance_matrix=identity_covariance(),
    )
    assert dict(result.weights) == {"A": D("0.5"), "B": D("0.5")}
    assert result.expected_return == D("0.10")
    assert result.variance == D("0.5")
    assert result.standard_deviation**2 == D("0.5")


def test_target_return_minimum_variance_frontier_matches_analytic_endpoints() -> None:
    result = calculate_efficient_frontier(
        expected_returns={"A": D("0.05"), "B": D("0.15")},
        covariance_matrix=identity_covariance(),
        target_returns=(D("0.05"), D("0.10"), D("0.15")),
    )
    assert tuple(dict(point.weights) for point in result.points) == (
        {"A": D("1"), "B": D("0")},
        {"A": D("0.5"), "B": D("0.5")},
        {"A": D("0"), "B": D("1")},
    )
    assert tuple(point.expected_return for point in result.points) == (
        D("0.05"),
        D("0.10"),
        D("0.15"),
    )
    assert tuple(point.variance for point in result.points) == (
        D("1"),
        D("0.5"),
        D("1"),
    )


def test_unrestricted_frontier_allows_short_positions_and_leverage() -> None:
    result = calculate_minimum_variance_portfolio(
        expected_returns={"A": D("0.05"), "B": D("0.15")},
        covariance_matrix=identity_covariance(),
        target_return=D("0.20"),
    )
    weights = dict(result.weights)
    assert weights["A"] == D("-0.5")
    assert weights["B"] == D("1.5")
    assert result.expected_return == D("0.20")
    assert result.target_return == D("0.20")


def test_three_asset_target_solution_preserves_constraints_and_direct_variance() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B", "C"),
        (
            (D("0.04"), D("0.01"), D("0.005")),
            (D("0.01"), D("0.09"), D("0.015")),
            (D("0.005"), D("0.015"), D("0.025")),
        ),
    )
    result = calculate_minimum_variance_portfolio(
        expected_returns={"A": D("0.05"), "B": D("0.12"), "C": D("0.20")},
        covariance_matrix=covariance,
        target_return=D("0.13"),
    )
    weights = tuple(weight for _, weight in result.weights)
    means = (D("0.05"), D("0.12"), D("0.20"))
    assert sum(weights, D("0")) == D("1")
    assert sum(
        (weight * mean for weight, mean in zip(weights, means, strict=True)),
        D("0"),
    ) == D("0.13")
    with localcontext() as context:
        context.prec = 50
        direct_variance = sum(
            (
                weights[row]
                * covariance.values[row][column]
                * weights[column]
                for row in range(3)
                for column in range(3)
            ),
            D("0"),
        )
    assert abs(result.variance - direct_variance) < D("1e-48")


def test_singular_psd_covariance_supports_a_unique_zero_variance_minimum() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B"),
        ((D("1"), D("-1")), (D("-1"), D("1"))),
    )
    result = calculate_global_minimum_variance_portfolio(
        expected_returns={"A": D("0.05"), "B": D("0.15")},
        covariance_matrix=covariance,
    )
    assert dict(result.weights) == {"A": D("0.5"), "B": D("0.5")}
    assert result.variance == D("0")
    assert result.standard_deviation == D("0")


def test_singular_kkt_system_is_rejected_when_solution_is_not_unique() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B"),
        ((D("0"), D("0")), (D("0"), D("0"))),
    )
    with pytest.raises(CalculationInputError, match="singular"):
        calculate_global_minimum_variance_portfolio(
            expected_returns={"A": D("0.05"), "B": D("0.15")},
            covariance_matrix=covariance,
        )


def test_equal_expected_returns_have_one_feasible_target_and_a_defined_gmv() -> None:
    result = calculate_minimum_variance_portfolio(
        expected_returns={"A": D("0.1"), "B": D("0.1")},
        covariance_matrix=identity_covariance(),
        target_return=D("0.1"),
    )
    assert result.target_return == D("0.1")
    assert result.expected_return == D("0.1")

    with pytest.raises(CalculationInputError, match="infeasible"):
        calculate_minimum_variance_portfolio(
            expected_returns={"A": D("0.1"), "B": D("0.1")},
            covariance_matrix=identity_covariance(),
            target_return=D("0.2"),
        )


def test_non_psd_covariance_is_rejected_not_adjusted_for_optimization() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B"),
        ((D("1"), D("2")), (D("2"), D("1"))),
    )
    with pytest.raises(CalculationInputError, match="not positive semidefinite"):
        calculate_global_minimum_variance_portfolio(
            expected_returns={"A": D("0.05"), "B": D("0.15")},
            covariance_matrix=covariance,
        )


@pytest.mark.parametrize(
    "targets, message",
    [
        ((), "At least one"),
        ((D("0.1"), D("0.1")), "duplicates"),
        ((0.1,), "Decimal"),
    ],
)
def test_efficient_frontier_rejects_empty_duplicate_and_non_decimal_targets(
    targets: tuple[Decimal, ...],
    message: str,
) -> None:
    with pytest.raises(CalculationInputError, match=message):
        calculate_efficient_frontier(
            expected_returns={"A": D("0.05"), "B": D("0.15")},
            covariance_matrix=identity_covariance(),
            target_returns=targets,
        )
