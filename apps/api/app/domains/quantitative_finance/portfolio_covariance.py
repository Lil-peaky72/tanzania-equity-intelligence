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

CorrelationMatrix = tuple[tuple[Decimal | None, ...], ...]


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
    values: CorrelationMatrix
    observation_counts: tuple[tuple[int, ...], ...]
    aligned_dates: tuple[tuple[tuple[date, ...], ...], ...]
    alignment: CovarianceAlignment
    is_positive_semidefinite: bool | None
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
    values, _, counts, aligned_dates = _aligned_matrices(
        series_maps,
        asset_ids,
        alignment,
    )
    return CovarianceMatrixResult(
        asset_ids=asset_ids,
        values=values,
        observation_counts=counts,
        aligned_dates=aligned_dates,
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
    _, values, counts, aligned_dates = _aligned_matrices(
        series_maps,
        asset_ids,
        alignment,
    )
    return CorrelationMatrixResult(
        asset_ids=asset_ids,
        values=values,
        observation_counts=counts,
        aligned_dates=aligned_dates,
        alignment=alignment,
        is_positive_semidefinite=_correlation_is_positive_semidefinite(values),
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


def _aligned_matrices(
    series_maps: dict[str, dict[date, Decimal | None]],
    asset_ids: tuple[str, ...],
    alignment: CovarianceAlignment,
) -> tuple[
    Matrix,
    CorrelationMatrix,
    tuple[tuple[int, ...], ...],
    tuple[tuple[tuple[date, ...], ...], ...],
]:
    size = len(asset_ids)
    covariance = [[Decimal("0") for _ in range(size)] for _ in range(size)]
    correlation: list[list[Decimal | None]] = [
        [Decimal("0") for _ in range(size)] for _ in range(size)
    ]
    counts = [[0 for _ in range(size)] for _ in range(size)]
    aligned_dates: list[list[tuple[date, ...]]] = [
        [() for _ in range(size)] for _ in range(size)
    ]
    common_dates = _common_valid_dates(series_maps, asset_ids)

    from .portfolio_analytics import calculate_covariance_analysis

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
                left_values = tuple(
                    series_maps[asset_ids[row]][item] for item in dates
                )
                right_values = tuple(
                    series_maps[asset_ids[column]][item] for item in dates
                )
                if any(value is None for value in left_values + right_values):
                    raise CalculationInputError(
                        "Missing values must be aligned out before calculation."
                    )
                pair_analysis = calculate_covariance_analysis(
                    (
                        tuple(value for value in left_values if value is not None),
                        tuple(value for value in right_values if value is not None),
                    )
                )
                pair_covariance = pair_analysis.covariance_matrix[0][1]
                pair_correlation = pair_analysis.correlation_matrix[0][1]
                covariance[row][column] = pair_covariance
                covariance[column][row] = pair_covariance
                correlation[row][column] = pair_correlation
                correlation[column][row] = pair_correlation
                counts[row][column] = len(dates)
                counts[column][row] = len(dates)
                aligned_dates[row][column] = dates
                aligned_dates[column][row] = dates

    covariance_values = _matrix_values(covariance, size)
    return (
        covariance_values,
        tuple(tuple(row) for row in correlation),
        tuple(tuple(row) for row in counts),
        tuple(tuple(row) for row in aligned_dates),
    )


def _correlation_is_positive_semidefinite(values: CorrelationMatrix) -> bool | None:
    if any(value is None for row in values for value in row):
        return None
    numeric_values = tuple(
        tuple(value for value in row if value is not None) for row in values
    )
    return _is_positive_semidefinite(numeric_values)
