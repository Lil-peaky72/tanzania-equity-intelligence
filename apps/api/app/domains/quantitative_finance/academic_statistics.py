"""Reproducible descriptive and simple bivariate statistical analysis.

Inputs are finite Decimal observations supplied in their original order.
No missing-value imputation, date alignment, winsorisation, or outlier removal
is performed. Users must prepare and document a comparable sample.
"""
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from .cost_of_capital import CalculationInputError, _finite_decimal

METHOD_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class DescriptiveStatisticsResult:
    count: int
    mean: Decimal
    median: Decimal
    minimum: Decimal
    maximum: Decimal
    range: Decimal
    population_variance: Decimal
    population_standard_deviation: Decimal
    sample_variance: Decimal | None
    sample_standard_deviation: Decimal | None
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class PearsonCorrelationResult:
    observation_count: int
    covariance: Decimal
    correlation_coefficient: Decimal
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class SimpleLinearRegressionResult:
    observation_count: int
    intercept: Decimal
    slope: Decimal
    correlation_coefficient: Decimal | None
    r_squared: Decimal | None
    residual_sum_of_squares: Decimal
    residual_standard_error: Decimal | None
    fitted_values: tuple[Decimal, ...]
    residuals: tuple[Decimal, ...]
    method_version: str = METHOD_VERSION


def calculate_descriptive_statistics(
    observations: Sequence[Decimal],
) -> DescriptiveStatisticsResult:
    """Calculate mean, median, range and population/sample dispersion.

    Sample variance and standard deviation are None for a one-observation
    sample; population dispersion remains defined for that supplied dataset.
    """
    values = _observations("observations", observations, minimum=1)
    count = len(values)
    total = Decimal(count)
    mean = sum(values, Decimal("0")) / total
    ordered = sorted(values)
    middle = count // 2
    median = (
        ordered[middle]
        if count % 2
        else (ordered[middle - 1] + ordered[middle]) / Decimal("2")
    )
    squared_deviations = tuple((value - mean) ** 2 for value in values)
    sum_squares = sum(squared_deviations, Decimal("0"))
    population_variance = sum_squares / total
    sample_variance = (
        sum_squares / Decimal(count - 1) if count > 1 else None
    )
    return DescriptiveStatisticsResult(
        count=count,
        mean=mean,
        median=median,
        minimum=ordered[0],
        maximum=ordered[-1],
        range=ordered[-1] - ordered[0],
        population_variance=population_variance,
        population_standard_deviation=population_variance.sqrt(),
        sample_variance=sample_variance,
        sample_standard_deviation=sample_variance.sqrt() if sample_variance is not None else None,
    )


def calculate_pearson_correlation(
    x_observations: Sequence[Decimal],
    y_observations: Sequence[Decimal],
) -> PearsonCorrelationResult:
    """Calculate paired sample covariance and Pearson's product-moment r.

    Pair order is significant. Inputs must already be aligned observations;
    the function never independently sorts, joins, or fills either series.
    """
    x_values, y_values = _paired_observations(x_observations, y_observations)
    count = Decimal(len(x_values))
    x_mean = sum(x_values, Decimal("0")) / count
    y_mean = sum(y_values, Decimal("0")) / count
    sxx = sum(((value - x_mean) ** 2 for value in x_values), Decimal("0"))
    syy = sum(((value - y_mean) ** 2 for value in y_values), Decimal("0"))
    cross = sum(
        ((x - x_mean) * (y - y_mean) for x, y in zip(x_values, y_values, strict=True)),
        Decimal("0"),
    )
    if sxx == 0 or syy == 0:
        raise CalculationInputError(
            "Pearson correlation is undefined when either variable has zero variance."
        )
    covariance = cross / Decimal(len(x_values) - 1)
    correlation = cross / (sxx * syy).sqrt()
    return PearsonCorrelationResult(
        observation_count=len(x_values),
        covariance=covariance,
        correlation_coefficient=correlation,
    )


def calculate_simple_linear_regression(
    x_observations: Sequence[Decimal],
    y_observations: Sequence[Decimal],
) -> SimpleLinearRegressionResult:
    """Fit ordinary least squares y = intercept + slope*x.

    This is an unweighted in-sample bivariate OLS fit with an intercept.
    It does not imply causation, correct for time-series dependence, or
    provide robust/clustered standard errors or confidence intervals.
    """
    x_values, y_values = _paired_observations(x_observations, y_observations)
    count = len(x_values)
    n = Decimal(count)
    x_mean = sum(x_values, Decimal("0")) / n
    y_mean = sum(y_values, Decimal("0")) / n
    sxx = sum(((value - x_mean) ** 2 for value in x_values), Decimal("0"))
    if sxx == 0:
        raise CalculationInputError(
            "Simple linear regression requires non-zero variance in x."
        )
    cross = sum(
        ((x - x_mean) * (y - y_mean) for x, y in zip(x_values, y_values, strict=True)),
        Decimal("0"),
    )
    slope = cross / sxx
    intercept = y_mean - slope * x_mean
    fitted = tuple(intercept + slope * value for value in x_values)
    residuals = tuple(y - fit for y, fit in zip(y_values, fitted, strict=True))
    residual_sum_squares = sum((value ** 2 for value in residuals), Decimal("0"))
    total_sum_squares = sum(((value - y_mean) ** 2 for value in y_values), Decimal("0"))
    r_squared = (
        Decimal("1") - residual_sum_squares / total_sum_squares
        if total_sum_squares != 0
        else None
    )
    correlation = (
        cross / (sxx * total_sum_squares).sqrt()
        if total_sum_squares != 0
        else None
    )
    residual_standard_error = (
        (residual_sum_squares / Decimal(count - 2)).sqrt()
        if count > 2
        else None
    )
    return SimpleLinearRegressionResult(
        observation_count=count,
        intercept=intercept,
        slope=slope,
        correlation_coefficient=correlation,
        r_squared=r_squared,
        residual_sum_of_squares=residual_sum_squares,
        residual_standard_error=residual_standard_error,
        fitted_values=fitted,
        residuals=residuals,
    )


def _observations(
    name: str, values: Sequence[Decimal], *, minimum: int
) -> tuple[Decimal, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise CalculationInputError(f"{name} must be a sequence of Decimal observations.")
    if len(values) < minimum:
        raise CalculationInputError(
            f"{name} must contain at least {minimum} observation(s)."
        )
    return tuple(
        _finite_decimal(f"{name}[{index}]", value)
        for index, value in enumerate(values)
    )


def _paired_observations(
    x_observations: Sequence[Decimal],
    y_observations: Sequence[Decimal],
) -> tuple[tuple[Decimal, ...], tuple[Decimal, ...]]:
    x_values = _observations("x_observations", x_observations, minimum=2)
    y_values = _observations("y_observations", y_observations, minimum=2)
    if len(x_values) != len(y_values):
        raise CalculationInputError(
            "x_observations and y_observations must have equal lengths."
        )
    return x_values, y_values
