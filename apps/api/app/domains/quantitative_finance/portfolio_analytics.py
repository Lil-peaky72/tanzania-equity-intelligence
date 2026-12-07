"""Deterministic portfolio return and risk statistics.

Returns are simple periodic returns expressed as Decimal fractions. Each asset
series must already be aligned to the same ordered observation dates. This
module performs no data retrieval, calendar alignment, currency conversion,
corporate-action adjustment, or assumption inference.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING, Sequence

from .cost_of_capital import CalculationInputError, _finite_decimal

if TYPE_CHECKING:
    from .portfolio_covariance import CovarianceMatrixResult

METHOD_VERSION = "1.0.0"
_ZERO = Decimal("0")
_ONE = Decimal("1")


@dataclass(frozen=True, slots=True)
class ReturnStatistics:
    observation_count: int
    arithmetic_mean: Decimal
    sample_variance: Decimal
    sample_standard_deviation: Decimal
    downside_deviation: Decimal
    maximum_drawdown: Decimal
    target_return: Decimal
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class CovarianceAnalysis:
    observation_count: int
    asset_means: tuple[Decimal, ...]
    covariance_matrix: tuple[tuple[Decimal, ...], ...]
    correlation_matrix: tuple[tuple[Decimal | None, ...], ...]
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class PortfolioRiskResult:
    expected_period_return: Decimal
    portfolio_variance: Decimal
    portfolio_standard_deviation: Decimal
    asset_weights: tuple[Decimal, ...]
    asset_expected_returns: tuple[Decimal, ...]
    marginal_risk_contributions: tuple[Decimal | None, ...]
    component_risk_contributions: tuple[Decimal, ...]
    percentage_risk_contributions: tuple[Decimal | None, ...]
    covariance_matrix: tuple[tuple[Decimal, ...], ...]
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class AnnualizedRiskResult:
    periods_per_year: int
    annualized_arithmetic_return: Decimal
    annualized_volatility: Decimal
    method_version: str = METHOD_VERSION


def calculate_return_statistics(
    returns: Sequence[Decimal], *, target_return: Decimal = _ZERO
) -> ReturnStatistics:
    """Calculate sample statistics for a single simple-return series.

    Downside deviation uses all observations in the denominator (N), with
    shortfalls measured relative to the explicitly supplied target return.
    Maximum drawdown compounds the supplied periodic simple returns from an
    initial wealth index of one.
    """
    values = _validated_returns("returns", returns, minimum_count=2)
    target = _finite_decimal("target_return", target_return)
    mean = sum(values, _ZERO) / Decimal(len(values))
    squared = tuple((value - mean) ** 2 for value in values)
    variance = sum(squared, _ZERO) / Decimal(len(values) - 1)
    downside_squares = tuple(
        min(value - target, _ZERO) ** 2 for value in values
    )
    downside = (
        sum(downside_squares, _ZERO) / Decimal(len(values))
    ).sqrt()
    wealth = _ONE
    peak = _ONE
    maximum_drawdown = _ZERO
    for value in values:
        wealth *= _ONE + value
        peak = max(peak, wealth)
        if peak > _ZERO:
            drawdown = (_ONE - wealth / peak)
            maximum_drawdown = max(maximum_drawdown, drawdown)
    return ReturnStatistics(
        observation_count=len(values),
        arithmetic_mean=mean,
        sample_variance=variance,
        sample_standard_deviation=variance.sqrt(),
        downside_deviation=downside,
        maximum_drawdown=maximum_drawdown,
        target_return=target,
    )


def calculate_covariance_analysis(
    asset_returns: Sequence[Sequence[Decimal]],
) -> CovarianceAnalysis:
    """Calculate sample covariance and Pearson correlation for aligned assets.

    The outer sequence is assets; each inner sequence contains returns in the
    same date order. Pairwise deletion is deliberately not supported: unequal
    series lengths are rejected rather than producing inconsistent samples.
    """
    matrix = _validated_asset_returns(asset_returns)
    asset_count = len(matrix)
    observation_count = len(matrix[0])
    means = tuple(
        sum(series, _ZERO) / Decimal(observation_count) for series in matrix
    )
    centered = tuple(
        tuple(value - means[index] for value in series)
        for index, series in enumerate(matrix)
    )
    covariance_rows: list[tuple[Decimal, ...]] = []
    for left in range(asset_count):
        row: list[Decimal] = []
        for right in range(asset_count):
            cross_products = (
                centered[left][period] * centered[right][period]
                for period in range(observation_count)
            )
            row.append(
                sum(cross_products, _ZERO) / Decimal(observation_count - 1)
            )
        covariance_rows.append(tuple(row))
    covariance = tuple(covariance_rows)
    standard_deviations = tuple(covariance[i][i].sqrt() for i in range(asset_count))
    correlation_rows: list[tuple[Decimal, ...]] = []
    for left in range(asset_count):
        row = []
        for right in range(asset_count):
            denominator = standard_deviations[left] * standard_deviations[right]
            row.append(
                None if denominator == _ZERO else covariance[left][right] / denominator
            )
        correlation_rows.append(tuple(row))
    return CovarianceAnalysis(
        observation_count=observation_count,
        asset_means=means,
        covariance_matrix=covariance,
        correlation_matrix=tuple(correlation_rows),
    )


def calculate_portfolio_risk(
    *,
    asset_returns: Sequence[Sequence[Decimal]],
    weights: Sequence[Decimal],
    allow_short_selling: bool = False,
) -> PortfolioRiskResult:
    """Calculate portfolio mean return, variance, volatility and risk attribution.

    Weights must sum exactly to one. Short positions are rejected unless the
    caller explicitly enables them. Risk contributions are Euler allocations:
    component_i = w_i * (Sigma w)_i / portfolio_sigma; their sum equals
    portfolio_sigma when portfolio variance is positive.
    """
    analysis = calculate_covariance_analysis(asset_returns)
    validated_weights = _validated_weights(
        weights, len(analysis.asset_means), allow_short_selling
    )
    return _portfolio_risk_from_moments(
        expected_returns=analysis.asset_means,
        covariance_matrix=analysis.covariance_matrix,
        weights=validated_weights,
    )


def calculate_portfolio_risk_from_covariance(
    *,
    expected_returns: Sequence[Decimal],
    covariance_matrix: CovarianceMatrixResult,
    weights: Sequence[Decimal],
    allow_short_selling: bool = False,
    allow_zero_variance: bool = False,
) -> PortfolioRiskResult:
    """Calculate risk from explicit expected returns and a validated covariance matrix.

    The covariance-matrix result carries asset order. Weights retain this
    module's established exact-sum and long-only-by-default conventions.
    Zero variance is rejected unless explicitly allowed; undefined marginal
    and percentage contributions are then represented by ``None``.
    """
    from ._portfolio_common import (
        _asset_ids,
        _calculation_context,
        _is_positive_semidefinite,
        _matrix_values,
    )
    from .portfolio_covariance import CovarianceMatrixResult

    if not isinstance(covariance_matrix, CovarianceMatrixResult):
        raise CalculationInputError(
            "covariance_matrix must be a CovarianceMatrixResult."
        )
    if not isinstance(allow_zero_variance, bool):
        raise CalculationInputError("allow_zero_variance must be boolean.")
    asset_ids = _asset_ids(covariance_matrix.asset_ids, name="covariance_matrix.asset_ids")
    matrix = _matrix_values(covariance_matrix.values, len(asset_ids))
    if not _is_positive_semidefinite(matrix):
        raise CalculationInputError(
            "Covariance matrix is not positive semidefinite; it will not be repaired."
        )
    if isinstance(expected_returns, (str, bytes)) or not isinstance(expected_returns, Sequence):
        raise CalculationInputError(
            "expected_returns must be a sequence with one value per asset."
        )
    if len(expected_returns) != len(asset_ids):
        raise CalculationInputError(
            "One expected return is required for each covariance-matrix asset."
        )
    expected = _validated_returns(
        "expected_returns",
        expected_returns,
        minimum_count=len(asset_ids),
    )
    if isinstance(weights, (str, bytes)) or not isinstance(weights, Sequence):
        raise CalculationInputError(
            "weights must be a sequence with one value per asset."
        )
    validated_weights = _validated_weights(
        weights,
        len(asset_ids),
        allow_short_selling,
    )
    with _calculation_context():
        return _portfolio_risk_from_moments(
            expected_returns=expected,
            covariance_matrix=matrix,
            weights=validated_weights,
            allow_zero_variance=allow_zero_variance,
        )


def _portfolio_risk_from_moments(
    *,
    expected_returns: tuple[Decimal, ...],
    covariance_matrix: tuple[tuple[Decimal, ...], ...],
    weights: tuple[Decimal, ...],
    allow_zero_variance: bool = False,
) -> PortfolioRiskResult:
    expected_return = sum(
        (weight * mean for weight, mean in zip(weights, expected_returns)),
        _ZERO,
    )
    covariance_times_weights = tuple(
        sum(
            (
                covariance_matrix[row][column]
                * weights[column]
                for column in range(len(weights))
            ),
            _ZERO,
        )
        for row in range(len(weights))
    )
    variance = sum(
        (
            weights[index] * covariance_times_weights[index]
            for index in range(len(weights))
        ),
        _ZERO,
    )
    if not variance.is_finite() or variance < _ZERO:
        raise CalculationInputError(
            "Portfolio variance cannot be negative or non-finite."
        )
    if variance == _ZERO:
        if not allow_zero_variance:
            raise CalculationInputError(
                "Portfolio variance must be finite and positive for risk attribution."
            )
        return PortfolioRiskResult(
            expected_period_return=expected_return,
            portfolio_variance=variance,
            portfolio_standard_deviation=_ZERO,
            asset_weights=weights,
            asset_expected_returns=expected_returns,
            marginal_risk_contributions=tuple(None for _ in weights),
            component_risk_contributions=tuple(_ZERO for _ in weights),
            percentage_risk_contributions=tuple(None for _ in weights),
            covariance_matrix=covariance_matrix,
        )
    volatility = variance.sqrt()
    marginal = tuple(value / volatility for value in covariance_times_weights)
    component = tuple(
        weights[index] * marginal[index]
        for index in range(len(weights))
    )
    percentage = tuple(value / volatility for value in component)
    return PortfolioRiskResult(
        expected_period_return=expected_return,
        portfolio_variance=variance,
        portfolio_standard_deviation=volatility,
        asset_weights=weights,
        asset_expected_returns=expected_returns,
        marginal_risk_contributions=marginal,
        component_risk_contributions=component,
        percentage_risk_contributions=percentage,
        covariance_matrix=covariance_matrix,
    )


def annualize_risk_statistics(
    *, arithmetic_mean: Decimal, standard_deviation: Decimal, periods_per_year: int
) -> AnnualizedRiskResult:
    """Annualize arithmetic mean and volatility using an explicit frequency.

    Arithmetic mean scales linearly by periods per year; volatility scales by
    the square root of periods per year. This is not a geometric annual return.
    """
    mean = _finite_decimal("arithmetic_mean", arithmetic_mean)
    deviation = _finite_decimal("standard_deviation", standard_deviation)
    if deviation < _ZERO:
        raise CalculationInputError("standard_deviation cannot be negative.")
    if isinstance(periods_per_year, bool) or not isinstance(periods_per_year, int):
        raise CalculationInputError("periods_per_year must be an integer.")
    if periods_per_year <= 0:
        raise CalculationInputError("periods_per_year must be positive.")
    factor = Decimal(periods_per_year)
    return AnnualizedRiskResult(
        periods_per_year=periods_per_year,
        annualized_arithmetic_return=mean * factor,
        annualized_volatility=deviation * factor.sqrt(),
    )


def _validated_returns(
    name: str, values: Sequence[Decimal], *, minimum_count: int
) -> tuple[Decimal, ...]:
    if isinstance(values, (str, bytes)) or not values:
        raise CalculationInputError(f"{name} must contain at least {minimum_count} observations.")
    result = tuple(
        _finite_decimal(f"{name}[{index}]", value)
        for index, value in enumerate(values)
    )
    if len(result) < minimum_count:
        raise CalculationInputError(
            f"{name} must contain at least {minimum_count} observations."
        )
    if any(value < -_ONE for value in result):
        raise CalculationInputError(
            "Simple returns cannot be less than -1 (a loss greater than 100%)."
        )
    return result


def _validated_asset_returns(
    asset_returns: Sequence[Sequence[Decimal]],
) -> tuple[tuple[Decimal, ...], ...]:
    if isinstance(asset_returns, (str, bytes)) or not asset_returns:
        raise CalculationInputError("At least one asset return series is required.")
    matrix = tuple(
        _validated_returns(f"asset_returns[{index}]", series, minimum_count=2)
        for index, series in enumerate(asset_returns)
    )
    observation_counts = {len(series) for series in matrix}
    if len(observation_counts) != 1:
        raise CalculationInputError(
            "All asset return series must have equal, pre-aligned observation counts."
        )
    return matrix


def _validated_weights(
    weights: Sequence[Decimal], asset_count: int, allow_short_selling: bool
) -> tuple[Decimal, ...]:
    if isinstance(allow_short_selling, bool) is False:
        raise CalculationInputError("allow_short_selling must be boolean.")
    if isinstance(weights, (str, bytes)) or len(weights) != asset_count:
        raise CalculationInputError("One portfolio weight is required for each asset.")
    values = tuple(
        _finite_decimal(f"weights[{index}]", value)
        for index, value in enumerate(weights)
    )
    if not allow_short_selling and any(value < _ZERO for value in values):
        raise CalculationInputError(
            "Negative weights require allow_short_selling=True."
        )
    if sum(values, _ZERO) != _ONE:
        raise CalculationInputError("Portfolio weights must sum exactly to 1.")
    return values
