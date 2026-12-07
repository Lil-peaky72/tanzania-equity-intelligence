"""Time-series risk statistics and portfolio risk decomposition."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction

from ._portfolio_common import (
    METHOD_VERSION,
    PortfolioWeights,
    _asset_ids,
    _calculation_context,
    _fraction_to_decimal,
    _is_positive_semidefinite,
    _mapping_values,
    _matrix_values,
    _positive_integer,
    _return_value,
)
from .cost_of_capital import CalculationInputError, _finite_decimal
from .portfolio_covariance import CovarianceMatrixResult
from .portfolio_returns import _validated_returns


@dataclass(frozen=True, slots=True)
class ReturnRiskStatistics:
    observation_count: int
    returns: tuple[Decimal, ...]
    arithmetic_mean_return: Decimal
    sample_variance: Decimal
    sample_standard_deviation: Decimal
    downside_target: Decimal
    downside_deviation: Decimal
    maximum_drawdown: Decimal
    periods_per_year: int | None
    annualised_volatility: Decimal | None
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class PortfolioRiskResult:
    asset_ids: tuple[str, ...]
    weights: PortfolioWeights
    expected_asset_returns: tuple[tuple[str, Decimal], ...]
    covariance_matrix: CovarianceMatrixResult
    expected_return: Decimal
    variance: Decimal
    standard_deviation: Decimal
    marginal_contributions: tuple[tuple[str, Decimal | None], ...]
    component_contributions: tuple[tuple[str, Decimal], ...]
    method_version: str = METHOD_VERSION


def calculate_return_risk_statistics(
    returns: Sequence[Decimal],
    *,
    downside_target: Decimal = Decimal("0"),
    periods_per_year: int | None = None,
) -> ReturnRiskStatistics:
    """Calculate sample return dispersion and a target-based downside deviation.

    Downside deviation is the root mean square of shortfalls below the target,
    divided by all observations (not only shortfall observations). Maximum
    drawdown is reported as a non-positive simple-return percentage.
    """
    values = _validated_returns(returns, name="returns")
    if len(values) < 2:
        raise CalculationInputError(
            "At least two observations are required for sample variance."
        )
    target = _finite_decimal("downside_target", downside_target)
    frequency = (
        None
        if periods_per_year is None
        else _positive_integer("periods_per_year", periods_per_year)
    )

    with _calculation_context():
        count = Decimal(len(values))
        mean = sum(values, Decimal("0")) / count
        squared_deviations = sum(
            ((value - mean) ** 2 for value in values),
            Decimal("0"),
        )
        sample_variance = squared_deviations / Decimal(len(values) - 1)
        standard_deviation = sample_variance.sqrt()
        downside_squares = sum(
            (
                min(value - target, Decimal("0")) ** 2
                for value in values
            ),
            Decimal("0"),
        )
        downside_deviation = (downside_squares / count).sqrt()
        maximum_drawdown = _maximum_drawdown(values)
        annualised_volatility = (
            None
            if frequency is None
            else standard_deviation * Decimal(frequency).sqrt()
        )

    return ReturnRiskStatistics(
        observation_count=len(values),
        returns=values,
        arithmetic_mean_return=mean,
        sample_variance=sample_variance,
        sample_standard_deviation=standard_deviation,
        downside_target=target,
        downside_deviation=downside_deviation,
        maximum_drawdown=maximum_drawdown,
        periods_per_year=frequency,
        annualised_volatility=annualised_volatility,
    )


def calculate_portfolio_risk(
    *,
    weights: Mapping[str, Decimal],
    expected_returns: Mapping[str, Decimal],
    covariance_matrix: CovarianceMatrixResult,
) -> PortfolioRiskResult:
    """Calculate expected return, variance and Euler volatility contributions."""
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
    ordered_weights = _mapping_values(
        weights,
        asset_ids,
        name="weights",
        require_fully_invested=True,
    )
    ordered_returns = tuple(
        _return_value(f"expected_returns[{asset_id}]", value)
        for asset_id, value in zip(
            asset_ids,
            _mapping_values(expected_returns, asset_ids, name="expected_returns"),
            strict=True,
        )
    )

    with _calculation_context():
        exposures = tuple(
            sum(
                (
                    matrix[row][column] * ordered_weights[column]
                    for column in range(len(asset_ids))
                ),
                Decimal("0"),
            )
            for row in range(len(asset_ids))
        )
        expected_return = sum(
            (
                weight * value
                for weight, value in zip(ordered_weights, ordered_returns, strict=True)
            ),
            Decimal("0"),
        )
        exact_variance = sum(
            (
                Fraction(ordered_weights[row])
                * Fraction(matrix[row][column])
                * Fraction(ordered_weights[column])
                for row in range(len(asset_ids))
                for column in range(len(asset_ids))
            ),
            Fraction(0),
        )
        if exact_variance < 0:
            raise CalculationInputError("Portfolio variance cannot be negative.")
        variance = _fraction_to_decimal(exact_variance)
        standard_deviation = variance.sqrt()
        if exact_variance == 0:
            marginal = tuple((asset_id, None) for asset_id in asset_ids)
            component = tuple((asset_id, Decimal("0")) for asset_id in asset_ids)
        else:
            marginal = tuple(
                (asset_id, exposure / standard_deviation)
                for asset_id, exposure in zip(asset_ids, exposures, strict=True)
            )
            component = tuple(
                (asset_id, weight * exposure / standard_deviation)
                for asset_id, weight, exposure in zip(
                    asset_ids,
                    ordered_weights,
                    exposures,
                    strict=True,
                )
            )

    return PortfolioRiskResult(
        asset_ids=asset_ids,
        weights=tuple(zip(asset_ids, ordered_weights, strict=True)),
        expected_asset_returns=tuple(zip(asset_ids, ordered_returns, strict=True)),
        covariance_matrix=covariance_matrix,
        expected_return=expected_return,
        variance=variance,
        standard_deviation=standard_deviation,
        marginal_contributions=marginal,
        component_contributions=component,
    )


def _maximum_drawdown(returns: tuple[Decimal, ...]) -> Decimal:
    wealth = Decimal("1")
    peak = Decimal("1")
    maximum_drawdown = Decimal("0")
    for value in returns:
        wealth *= Decimal("1") + value
        peak = max(peak, wealth)
        drawdown = wealth / peak - Decimal("1")
        maximum_drawdown = min(maximum_drawdown, drawdown)
    return maximum_drawdown
