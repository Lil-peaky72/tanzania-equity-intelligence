"""Transparent unconstrained Markowitz minimum-variance calculations."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from ._portfolio_common import (
    METHOD_VERSION,
    PortfolioWeights,
    _asset_ids,
    _calculation_context,
    _is_positive_semidefinite,
    _mapping_values,
    _matrix_values,
    _return_value,
    _solve_linear_system,
)
from .cost_of_capital import CalculationInputError, _finite_decimal
from .portfolio_covariance import CovarianceMatrixResult
from .portfolio_analytics import (
    PortfolioRiskResult,
    calculate_portfolio_risk_from_covariance,
)

OPTIMIZATION_RESIDUAL_TOLERANCE = Decimal("1e-40")


@dataclass(frozen=True, slots=True)
class MinimumVariancePortfolioResult:
    asset_ids: tuple[str, ...]
    weights: PortfolioWeights
    expected_asset_returns: tuple[tuple[str, Decimal], ...]
    covariance_matrix: CovarianceMatrixResult
    expected_return: Decimal
    target_return: Decimal | None
    variance: Decimal
    standard_deviation: Decimal
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class EfficientFrontierResult:
    points: tuple[MinimumVariancePortfolioResult, ...]
    method_version: str = METHOD_VERSION


def calculate_minimum_variance_portfolio(
    *,
    expected_returns: Mapping[str, Decimal],
    covariance_matrix: CovarianceMatrixResult,
    target_return: Decimal | None = None,
) -> MinimumVariancePortfolioResult:
    """Minimise w'Σw with 1'w=1 and an optional expected-return equality.

    Short selling and unrestricted gross leverage are permitted. Covariance
    matrices must be symmetric and positive semidefinite; singular KKT systems
    are rejected because they do not identify a unique solution.
    """
    asset_ids, means, covariance = _validated_inputs(
        expected_returns=expected_returns,
        covariance_matrix=covariance_matrix,
    )
    target = (
        None
        if target_return is None
        else _finite_decimal("target_return", target_return)
    )
    requested_target = target

    if target is not None and len(set(means)) == 1:
        if target != means[0]:
            raise CalculationInputError(
                "Target return is infeasible when all asset expected returns are equal."
            )
        target = None

    with _calculation_context():
        solution = _solve_kkt_system(covariance, means, target)
    weights = solution[: len(asset_ids)]
    risk = calculate_portfolio_risk_from_covariance(
        weights=weights,
        expected_returns=means,
        covariance_matrix=covariance_matrix,
        allow_short_selling=True,
        allow_zero_variance=True,
    )
    if target is not None:
        with _calculation_context():
            residual = abs(risk.expected_period_return - target)
        if residual > OPTIMIZATION_RESIDUAL_TOLERANCE:
            raise CalculationInputError(
                "Optimization did not satisfy the requested expected-return constraint."
            )
    return _result_from_risk(risk, covariance_matrix, requested_target)


def calculate_global_minimum_variance_portfolio(
    *,
    expected_returns: Mapping[str, Decimal],
    covariance_matrix: CovarianceMatrixResult,
) -> MinimumVariancePortfolioResult:
    """Calculate the global minimum-variance fully-invested portfolio."""
    return calculate_minimum_variance_portfolio(
        expected_returns=expected_returns,
        covariance_matrix=covariance_matrix,
    )


def calculate_efficient_frontier(
    *,
    expected_returns: Mapping[str, Decimal],
    covariance_matrix: CovarianceMatrixResult,
    target_returns: Sequence[Decimal],
) -> EfficientFrontierResult:
    """Calculate minimum-variance portfolios for each explicit target return."""
    if isinstance(target_returns, (str, bytes)) or not isinstance(
        target_returns, Sequence
    ):
        raise CalculationInputError("target_returns must be a non-empty Decimal sequence.")
    if not target_returns:
        raise CalculationInputError("At least one target return is required.")
    targets = tuple(
        _finite_decimal(f"target_returns[{index}]", value)
        for index, value in enumerate(target_returns)
    )
    if len(set(targets)) != len(targets):
        raise CalculationInputError("target_returns must not contain duplicates.")
    points = tuple(
        calculate_minimum_variance_portfolio(
            expected_returns=expected_returns,
            covariance_matrix=covariance_matrix,
            target_return=target,
        )
        for target in targets
    )
    return EfficientFrontierResult(points=points)


def _validated_inputs(
    *,
    expected_returns: Mapping[str, Decimal],
    covariance_matrix: CovarianceMatrixResult,
) -> tuple[tuple[str, ...], tuple[Decimal, ...], CovarianceMatrixResult]:
    if not isinstance(covariance_matrix, CovarianceMatrixResult):
        raise CalculationInputError(
            "covariance_matrix must be a CovarianceMatrixResult."
        )
    asset_ids = _asset_ids(covariance_matrix.asset_ids, name="covariance_matrix.asset_ids")
    matrix = _matrix_values(covariance_matrix.values, len(asset_ids))
    if not _is_positive_semidefinite(matrix):
        raise CalculationInputError(
            "Covariance matrix is not positive semidefinite; it will not be repaired."
        )
    means = tuple(
        _return_value(f"expected_returns[{asset_id}]", value)
        for asset_id, value in zip(
            asset_ids,
            _mapping_values(expected_returns, asset_ids, name="expected_returns"),
            strict=True,
        )
    )
    return asset_ids, means, covariance_matrix


def _solve_kkt_system(
    covariance: CovarianceMatrixResult,
    expected_returns: tuple[Decimal, ...],
    target_return: Decimal | None,
) -> tuple[Decimal, ...]:
    matrix = covariance.values
    size = len(matrix)
    constraint_count = 1 if target_return is None else 2
    system_size = size + constraint_count
    system = [
        [Decimal("0") for _ in range(system_size)]
        for _ in range(system_size)
    ]
    rhs = [Decimal("0") for _ in range(system_size)]

    for row in range(size):
        for column in range(size):
            system[row][column] = Decimal("2") * matrix[row][column]
        system[row][size] = Decimal("1")
        system[size][row] = Decimal("1")

    rhs[size] = Decimal("1")
    if target_return is not None:
        target_constraint = size + 1
        for index, mean in enumerate(expected_returns):
            system[index][target_constraint] = mean
            system[target_constraint][index] = mean
        rhs[target_constraint] = target_return
    return _solve_linear_system(system, rhs)


def _result_from_risk(
    risk: PortfolioRiskResult,
    covariance_matrix: CovarianceMatrixResult,
    target_return: Decimal | None,
) -> MinimumVariancePortfolioResult:
    return MinimumVariancePortfolioResult(
        asset_ids=covariance_matrix.asset_ids,
        weights=tuple(zip(covariance_matrix.asset_ids, risk.asset_weights, strict=True)),
        expected_asset_returns=tuple(
            zip(covariance_matrix.asset_ids, risk.asset_expected_returns, strict=True)
        ),
        covariance_matrix=covariance_matrix,
        expected_return=risk.expected_period_return,
        target_return=target_return,
        variance=risk.portfolio_variance,
        standard_deviation=risk.portfolio_standard_deviation,
    )
