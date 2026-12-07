"""Sample covariance and correlation matrices with explicit date alignment."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from ._portfolio_common import (
    METHOD_VERSION,
    Matrix,
    _asset_ids,
    _calculation_context,
    _is_positive_semidefinite,
    _matrix_values,
)
from .cost_of_capital import CalculationInputError
from .portfolio_returns import AssetReturnSeries, _series_maps


class CovarianceAlignment(StrEnum):
    PAIRWISE = "pairwise"
    COMMON_DATES = "common_dates"
    EXPLICIT = "explicit"


@dataclass(frozen=True, slots=True)
class CovarianceMatrixResult:
    asset_ids: tuple[str, ...]
    values: Matrix
    observation_counts: tuple[tuple[int, ...], ...]
    aligned_dates: tuple[tuple[tuple[date, ...], ...], ...]
    alignment: CovarianceAlignment
    is_positive_semidefinite: bool
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class CorrelationMatrixResult:
    asset_ids: tuple[str, ...]
    values: Matrix
    observation_counts: tuple[tuple[int, ...], ...]
    aligned_dates: tuple[tuple[tuple[date, ...], ...], ...]
    alignment: CovarianceAlignment
    is_positive_semidefinite: bool
    method_version: str = METHOD_VERSION


def calculate_covariance_matrix(
    asset_series: Sequence[AssetReturnSeries],
    *,
    alignment: CovarianceAlignment = CovarianceAlignment.PAIRWISE,
) -> CovarianceMatrixResult:
    """Calculate pairwise sample covariance using matched calendar dates.

    PAIRWISE uses each asset pair's non-missing date intersection and can
    produce a non-PSD matrix. COMMON_DATES uses the same complete dates for
    every pair. A non-PSD result is returned unchanged and clearly flagged.
    """
    if not isinstance(alignment, CovarianceAlignment) or alignment not in (
        CovarianceAlignment.PAIRWISE,
        CovarianceAlignment.COMMON_DATES,
    ):
        raise CalculationInputError(
            "alignment must be CovarianceAlignment.PAIRWISE or COMMON_DATES."
        )
    series_maps = _series_maps(asset_series)
    asset_ids = tuple(series_maps)
    common_dates = _common_valid_dates(series_maps, asset_ids)
    size = len(asset_ids)
    matrix = [[Decimal("0") for _ in range(size)] for _ in range(size)]
    counts = [[0 for _ in range(size)] for _ in range(size)]
    aligned_dates = [[() for _ in range(size)] for _ in range(size)]

    with _calculation_context():
        for row in range(size):
            for column in range(row, size):
                dates = (
                    common_dates
                    if alignment is CovarianceAlignment.COMMON_DATES
                    else _pair_valid_dates(
                        series_maps[asset_ids[row]],
                        series_maps[asset_ids[column]],
                    )
                )
                left_values = tuple(series_maps[asset_ids[row]][item] for item in dates)
                right_values = tuple(series_maps[asset_ids[column]][item] for item in dates)
                covariance, _, _ = _sample_pair_moments(
                    left_values,
                    right_values,
                    label=f"{asset_ids[row]}/{asset_ids[column]}",
                )
                matrix[row][column] = covariance
                matrix[column][row] = covariance
                counts[row][column] = len(dates)
                counts[column][row] = len(dates)
                aligned_dates[row][column] = dates
                aligned_dates[column][row] = dates

    values = _matrix_values(matrix, size)
    return CovarianceMatrixResult(
        asset_ids=asset_ids,
        values=values,
        observation_counts=tuple(tuple(row) for row in counts),
        aligned_dates=tuple(tuple(row) for row in aligned_dates),
        alignment=alignment,
        is_positive_semidefinite=_is_positive_semidefinite(values),
    )


def calculate_correlation_matrix(
    asset_series: Sequence[AssetReturnSeries],
    *,
    alignment: CovarianceAlignment = CovarianceAlignment.PAIRWISE,
) -> CorrelationMatrixResult:
    """Calculate Pearson sample correlations from date-aligned return pairs."""
    if not isinstance(alignment, CovarianceAlignment) or alignment not in (
        CovarianceAlignment.PAIRWISE,
        CovarianceAlignment.COMMON_DATES,
    ):
        raise CalculationInputError(
            "alignment must be CovarianceAlignment.PAIRWISE or COMMON_DATES."
        )
    series_maps = _series_maps(asset_series)
    asset_ids = tuple(series_maps)
    common_dates = _common_valid_dates(series_maps, asset_ids)
    size = len(asset_ids)
    matrix = [[Decimal("0") for _ in range(size)] for _ in range(size)]
    counts = [[0 for _ in range(size)] for _ in range(size)]
    aligned_dates = [[() for _ in range(size)] for _ in range(size)]

    with _calculation_context():
        for row in range(size):
            for column in range(row, size):
                dates = (
                    common_dates
                    if alignment is CovarianceAlignment.COMMON_DATES
                    else _pair_valid_dates(
                        series_maps[asset_ids[row]],
                        series_maps[asset_ids[column]],
                    )
                )
                left_values = tuple(series_maps[asset_ids[row]][item] for item in dates)
                right_values = tuple(series_maps[asset_ids[column]][item] for item in dates)
                covariance, left_variance, right_variance = _sample_pair_moments(
                    left_values,
                    right_values,
                    label=f"{asset_ids[row]}/{asset_ids[column]}",
                )
                if left_variance == 0 or right_variance == 0:
                    raise CalculationInputError(
                        f"Correlation is undefined for zero-variance pair "
                        f"{asset_ids[row]}/{asset_ids[column]}."
                    )
                correlation = covariance / (left_variance * right_variance).sqrt()
                matrix[row][column] = correlation
                matrix[column][row] = correlation
                counts[row][column] = len(dates)
                counts[column][row] = len(dates)
                aligned_dates[row][column] = dates
                aligned_dates[column][row] = dates

    values = _matrix_values(matrix, size, name="correlation_matrix")
    return CorrelationMatrixResult(
        asset_ids=asset_ids,
        values=values,
        observation_counts=tuple(tuple(row) for row in counts),
        aligned_dates=tuple(tuple(row) for row in aligned_dates),
        alignment=alignment,
        is_positive_semidefinite=_is_positive_semidefinite(values),
    )


def covariance_matrix_from_values(
    asset_ids: Sequence[str],
    values: Sequence[Sequence[Decimal]],
) -> CovarianceMatrixResult:
    """Validate an explicit covariance matrix without modifying its entries."""
    identifiers = _asset_ids(asset_ids)
    matrix = _matrix_values(values, len(identifiers))
    counts = tuple(tuple(0 for _ in identifiers) for _ in identifiers)
    aligned_dates = tuple(tuple(() for _ in identifiers) for _ in identifiers)
    return CovarianceMatrixResult(
        asset_ids=identifiers,
        values=matrix,
        observation_counts=counts,
        aligned_dates=aligned_dates,
        alignment=CovarianceAlignment.EXPLICIT,
        is_positive_semidefinite=_is_positive_semidefinite(matrix),
    )


def _common_valid_dates(
    series_maps: dict[str, dict[date, Decimal | None]],
    asset_ids: tuple[str, ...],
) -> tuple[date, ...]:
    valid_sets = [
        {
            observation_date
            for observation_date, value in series_maps[asset_id].items()
            if value is not None
        }
        for asset_id in asset_ids
    ]
    return tuple(sorted(set.intersection(*valid_sets)))


def _pair_valid_dates(
    left: dict[date, Decimal | None],
    right: dict[date, Decimal | None],
) -> tuple[date, ...]:
    return tuple(
        sorted(
            observation_date
            for observation_date, value in left.items()
            if value is not None
            and observation_date in right
            and right[observation_date] is not None
        )
    )


def _sample_pair_moments(
    left: tuple[Decimal | None, ...],
    right: tuple[Decimal | None, ...],
    *,
    label: str,
) -> tuple[Decimal, Decimal, Decimal]:
    if len(left) != len(right) or len(left) < 2:
        raise CalculationInputError(
            f"At least two aligned observations are required for {label}."
        )
    if any(value is None for value in left + right):
        raise CalculationInputError("Missing values must be aligned out before calculation.")
    left_present = tuple(value for value in left if value is not None)
    right_present = tuple(value for value in right if value is not None)
    count = Decimal(len(left_present))
    left_mean = sum(left_present, Decimal("0")) / count
    right_mean = sum(right_present, Decimal("0")) / count
    covariance_sum = Decimal("0")
    left_variance_sum = Decimal("0")
    right_variance_sum = Decimal("0")
    for left_value, right_value in zip(left_present, right_present, strict=True):
        left_difference = left_value - left_mean
        right_difference = right_value - right_mean
        covariance_sum += left_difference * right_difference
        left_variance_sum += left_difference * left_difference
        right_variance_sum += right_difference * right_difference
    denominator = Decimal(len(left_present) - 1)
    return (
        covariance_sum / denominator,
        left_variance_sum / denominator,
        right_variance_sum / denominator,
    )
