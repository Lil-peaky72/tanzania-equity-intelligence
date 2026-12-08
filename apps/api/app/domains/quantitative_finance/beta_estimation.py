"""Thin-trading-aware equity beta estimation.

Inputs are simple periodic returns already aligned to the same ordered dates.
This module does not fetch prices, align calendars, adjust corporate actions,
or infer a benchmark. OLS is the conventional estimate; Scholes-Williams and
Dimson are separately reported diagnostics, not automatic replacements.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from .cost_of_capital import CalculationInputError, _finite_decimal

METHOD_VERSION = "1.0.0"
_ZERO = Decimal("0")
_ONE = Decimal("1")


@dataclass(frozen=True, slots=True)
class BetaEstimationResult:
    observation_count: int
    dimson_observation_count: int
    ols_beta: Decimal
    scholes_williams_beta: Decimal
    dimson_beta: Decimal
    market_autocorrelation: Decimal
    ols_r_squared: Decimal
    method_version: str = METHOD_VERSION


def estimate_thin_trading_beta(
    *,
    asset_returns: Sequence[Decimal],
    market_returns: Sequence[Decimal],
) -> BetaEstimationResult:
    """Estimate OLS, Scholes-Williams and Dimson beta from aligned returns.

    Scholes-Williams uses lagged, contemporaneous and leading univariate
    slopes, adjusted by 1 + 2*rho_m where rho_m is first-order market
    autocorrelation. Dimson beta is the sum of coefficients from a multiple
    regression of asset_t on market_(t-1), market_t and market_(t+1), with an
    intercept. At least four aligned observations are required.
    """
    asset = _validated_series("asset_returns", asset_returns)
    market = _validated_series("market_returns", market_returns)
    if len(asset) != len(market):
        raise CalculationInputError(
            "Asset and market returns must have equal, pre-aligned observation counts."
        )
    if len(asset) < 4:
        raise CalculationInputError(
            "At least 4 aligned observations are required for lead/lag beta estimation."
        )

    ols_beta, ols_r_squared = _simple_regression_beta(asset, market)

    lag_beta, _ = _simple_regression_beta(asset[1:], market[:-1])
    lead_beta, _ = _simple_regression_beta(asset[:-1], market[1:])
    market_autocorrelation = _correlation(market[1:], market[:-1])
    adjustment = _ONE + Decimal("2") * market_autocorrelation
    if adjustment == _ZERO:
        raise CalculationInputError(
            "Scholes-Williams adjustment is zero; adjusted beta is undefined."
        )
    scholes_williams = (lag_beta + ols_beta + lead_beta) / adjustment

    dimson_asset = asset[1:-1]
    dimson_lag = market[:-2]
    dimson_current = market[1:-1]
    dimson_lead = market[2:]
    dimson_coefficients = _multiple_regression_coefficients(
        dimson_asset, (dimson_lag, dimson_current, dimson_lead)
    )
    dimson_beta = sum(dimson_coefficients, _ZERO)

    return BetaEstimationResult(
        observation_count=len(asset),
        dimson_observation_count=len(dimson_asset),
        ols_beta=ols_beta,
        scholes_williams_beta=scholes_williams,
        dimson_beta=dimson_beta,
        market_autocorrelation=market_autocorrelation,
        ols_r_squared=ols_r_squared,
    )


def _validated_series(name: str, values: Sequence[Decimal]) -> tuple[Decimal, ...]:
    if isinstance(values, (str, bytes)) or len(values) == 0:
        raise CalculationInputError(f"{name} must contain observations.")
    result = tuple(
        _finite_decimal(f"{name}[{index}]", value)
        for index, value in enumerate(values)
    )
    if any(value < -_ONE for value in result):
        raise CalculationInputError(
            "Simple returns cannot be less than -1 (a loss greater than 100%)."
        )
    return result


def _mean(values: Sequence[Decimal]) -> Decimal:
    return sum(values, _ZERO) / Decimal(len(values))


def _sample_covariance(left: Sequence[Decimal], right: Sequence[Decimal]) -> Decimal:
    if len(left) != len(right) or len(left) < 2:
        raise CalculationInputError("Regression samples must have equal length of at least 2.")
    left_mean = _mean(left)
    right_mean = _mean(right)
    return sum(
        ((x - left_mean) * (y - right_mean) for x, y in zip(left, right)),
        _ZERO,
    ) / Decimal(len(left) - 1)


def _sample_variance(values: Sequence[Decimal]) -> Decimal:
    return _sample_covariance(values, values)


def _simple_regression_beta(
    dependent: Sequence[Decimal], independent: Sequence[Decimal]
) -> tuple[Decimal, Decimal]:
    variance = _sample_variance(independent)
    if variance <= _ZERO:
        raise CalculationInputError("Market returns must have positive sample variance.")
    beta = _sample_covariance(dependent, independent) / variance
    dependent_variance = _sample_variance(dependent)
    if dependent_variance == _ZERO:
        return beta, _ZERO
    correlation = _sample_covariance(dependent, independent) / (
        dependent_variance * variance
    ).sqrt()
    return beta, correlation * correlation


def _correlation(left: Sequence[Decimal], right: Sequence[Decimal]) -> Decimal:
    left_variance = _sample_variance(left)
    right_variance = _sample_variance(right)
    if left_variance <= _ZERO or right_variance <= _ZERO:
        raise CalculationInputError(
            "Market returns must vary to estimate first-order autocorrelation."
        )
    return _sample_covariance(left, right) / (
        left_variance * right_variance
    ).sqrt()


def _multiple_regression_coefficients(
    dependent: Sequence[Decimal], regressors: Sequence[Sequence[Decimal]]
) -> tuple[Decimal, ...]:
    """Solve OLS normal equations including an intercept using pivoted elimination."""
    if len(dependent) < len(regressors) + 1:
        raise CalculationInputError(
            "Insufficient observations for the Dimson multiple regression."
        )
    columns = (tuple(_ONE for _ in dependent),) + tuple(tuple(x) for x in regressors)
    if any(len(column) != len(dependent) for column in columns):
        raise CalculationInputError("Dimson regression columns must have equal lengths.")
    size = len(columns)
    matrix = [
        [
            sum((columns[row][i] * columns[col][i] for i in range(len(dependent))), _ZERO)
            for col in range(size)
        ]
        for row in range(size)
    ]
    vector = [
        sum((columns[row][i] * dependent[i] for i in range(len(dependent))), _ZERO)
        for row in range(size)
    ]

    for pivot in range(size):
        best = max(range(pivot, size), key=lambda row: abs(matrix[row][pivot]))
        if matrix[best][pivot] == _ZERO:
            raise CalculationInputError(
                "Dimson regression is singular; lead/lag market returns are collinear."
            )
        if best != pivot:
            matrix[pivot], matrix[best] = matrix[best], matrix[pivot]
            vector[pivot], vector[best] = vector[best], vector[pivot]
        divisor = matrix[pivot][pivot]
        matrix[pivot] = [value / divisor for value in matrix[pivot]]
        vector[pivot] /= divisor
        for row in range(size):
            if row == pivot:
                continue
            factor = matrix[row][pivot]
            if factor == _ZERO:
                continue
            matrix[row] = [
                matrix[row][col] - factor * matrix[pivot][col]
                for col in range(size)
            ]
            vector[row] -= factor * vector[pivot]
    return tuple(vector[1:])
