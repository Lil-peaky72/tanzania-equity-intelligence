"""Benchmark-relative and risk-adjusted portfolio performance metrics.

Inputs are aligned periodic simple returns and a constant periodic risk-free
rate, all expressed as finite Decimal fractions. No data is fetched or inferred.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from .cost_of_capital import CalculationInputError, _finite_decimal

METHOD_VERSION = "1.0.0"
_ZERO = Decimal("0")
_ONE = Decimal("1")


@dataclass(frozen=True, slots=True)
class BenchmarkPerformanceResult:
    observation_count: int
    risk_free_rate_per_period: Decimal
    asset_arithmetic_mean: Decimal
    benchmark_arithmetic_mean: Decimal
    beta: Decimal
    jensen_alpha_per_period: Decimal
    sharpe_ratio_annualized: Decimal
    sortino_ratio_annualized: Decimal
    treynor_ratio_annualized: Decimal
    tracking_error_annualized: Decimal
    information_ratio_annualized: Decimal
    method_version: str = METHOD_VERSION


def calculate_benchmark_performance(
    *,
    asset_returns: Sequence[Decimal],
    benchmark_returns: Sequence[Decimal],
    risk_free_rate_per_period: Decimal,
    periods_per_year: int,
) -> BenchmarkPerformanceResult:
    """Calculate CAPM-style beta/alpha and annualized performance ratios.

    Asset and benchmark returns must be aligned observations of periodic simple
    returns on the same currency and total-return basis. The risk-free rate is
    a constant rate per observation period. Annualization frequency is explicit.

    Sharpe uses sample standard deviation of asset returns; Sortino uses the
    root-mean-square shortfall of asset excess returns relative to zero, with
    all observations in the denominator. Treynor uses annualized arithmetic
    excess return divided by beta. Information ratio uses annualized arithmetic
    active return divided by annualized sample tracking error.
    """
    asset = _validated_series("asset_returns", asset_returns)
    benchmark = _validated_series("benchmark_returns", benchmark_returns)
    if len(asset) != len(benchmark):
        raise CalculationInputError(
            "Asset and benchmark returns must have equal aligned observation counts."
        )
    frequency = _validated_frequency(periods_per_year)
    rf = _finite_decimal("risk_free_rate_per_period", risk_free_rate_per_period)

    count = Decimal(len(asset))
    asset_mean = sum(asset, _ZERO) / count
    benchmark_mean = sum(benchmark, _ZERO) / count
    asset_excess = tuple(value - rf for value in asset)
    active = tuple(left - right for left, right in zip(asset, benchmark))
    excess_mean = sum(asset_excess, _ZERO) / count
    active_mean = sum(active, _ZERO) / count

    asset_variance = _sample_variance(asset, asset_mean)
    benchmark_variance = _sample_variance(benchmark, benchmark_mean)
    tracking_variance = _sample_variance(active, active_mean)
    if benchmark_variance <= _ZERO:
        raise CalculationInputError(
            "Benchmark sample variance must be positive to calculate beta."
        )
    beta = _sample_covariance(asset, benchmark, asset_mean, benchmark_mean) / benchmark_variance
    alpha = excess_mean - beta * (benchmark_mean - rf)

    asset_volatility = asset_variance.sqrt()
    tracking_error = tracking_variance.sqrt()
    downside_deviation = (
        sum((min(value, _ZERO) ** 2 for value in asset_excess), _ZERO) / count
    ).sqrt()
    if asset_volatility == _ZERO:
        raise CalculationInputError(
            "Asset sample volatility must be positive to calculate Sharpe ratio."
        )
    if downside_deviation == _ZERO:
        raise CalculationInputError(
            "Downside deviation must be positive to calculate Sortino ratio."
        )
    if beta == _ZERO:
        raise CalculationInputError(
            "Asset beta must be non-zero to calculate Treynor ratio."
        )
    if tracking_error == _ZERO:
        raise CalculationInputError(
            "Tracking error must be positive to calculate information ratio."
        )

    root_frequency = frequency.sqrt()
    return BenchmarkPerformanceResult(
        observation_count=len(asset),
        risk_free_rate_per_period=rf,
        asset_arithmetic_mean=asset_mean,
        benchmark_arithmetic_mean=benchmark_mean,
        beta=beta,
        jensen_alpha_per_period=alpha,
        sharpe_ratio_annualized=(excess_mean / asset_volatility) * root_frequency,
        sortino_ratio_annualized=(excess_mean / downside_deviation) * root_frequency,
        treynor_ratio_annualized=(excess_mean * frequency) / beta,
        tracking_error_annualized=tracking_error * root_frequency,
        information_ratio_annualized=(active_mean / tracking_error) * root_frequency,
    )


def _validated_series(name: str, values: Sequence[Decimal]) -> tuple[Decimal, ...]:
    if isinstance(values, (str, bytes)) or len(values) < 2:
        raise CalculationInputError(f"{name} must contain at least 2 observations.")
    result = tuple(
        _finite_decimal(f"{name}[{index}]", value)
        for index, value in enumerate(values)
    )
    if any(value < -_ONE for value in result):
        raise CalculationInputError(
            "Simple returns cannot be less than -1 (a loss greater than 100%)."
        )
    return result


def _validated_frequency(value: int) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, int):
        raise CalculationInputError("periods_per_year must be an integer.")
    if value <= 0:
        raise CalculationInputError("periods_per_year must be positive.")
    return Decimal(value)


def _sample_variance(values: tuple[Decimal, ...], mean: Decimal) -> Decimal:
    return sum(((value - mean) ** 2 for value in values), _ZERO) / Decimal(len(values) - 1)


def _sample_covariance(
    left: tuple[Decimal, ...],
    right: tuple[Decimal, ...],
    left_mean: Decimal,
    right_mean: Decimal,
) -> Decimal:
    return sum(
        (
            (left_value - left_mean) * (right_value - right_mean)
            for left_value, right_value in zip(left, right)
        ),
        _ZERO,
    ) / Decimal(len(left) - 1)
