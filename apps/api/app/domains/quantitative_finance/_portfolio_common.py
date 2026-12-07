"""Shared validation and numerical helpers for portfolio analytics."""

from collections.abc import Mapping, Sequence
from contextlib import contextmanager
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
from typing import Iterator, TypeAlias

from .cost_of_capital import CalculationInputError, _finite_decimal

PortfolioWeights: TypeAlias = tuple[tuple[str, Decimal], ...]
Matrix: TypeAlias = tuple[tuple[Decimal, ...], ...]

METHOD_VERSION = "1.0.0"
CALCULATION_PRECISION = 50
WEIGHT_SUM_TOLERANCE = Decimal("1e-40")


@contextmanager
def _calculation_context() -> Iterator[None]:
    with localcontext() as context:
        context.prec = CALCULATION_PRECISION
        context.rounding = ROUND_HALF_EVEN
        yield


def _asset_ids(values: Sequence[str], *, name: str = "asset_ids") -> tuple[str, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise CalculationInputError(f"{name} must be a non-empty sequence of asset IDs.")
    if not values:
        raise CalculationInputError(f"{name} must contain at least one asset ID.")
    result: list[str] = []
    seen: set[str] = set()
    for index, value in enumerate(values):
        if not isinstance(value, str) or not value.strip():
            raise CalculationInputError(f"{name}[{index}] must be a non-empty string.")
        if value != value.strip():
            raise CalculationInputError(
                f"{name}[{index}] must not contain surrounding whitespace."
            )
        asset_id = value
        if asset_id in seen:
            raise CalculationInputError(f"{name} must not contain duplicate asset IDs.")
        seen.add(asset_id)
        result.append(asset_id)
    return tuple(result)


def _mapping_values(
    values: Mapping[str, Decimal],
    asset_ids: tuple[str, ...],
    *,
    name: str,
    require_fully_invested: bool = False,
) -> tuple[Decimal, ...]:
    if not isinstance(values, Mapping):
        raise CalculationInputError(f"{name} must be supplied as an asset-ID mapping.")
    expected = set(asset_ids)
    actual = set(values)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected, key=str)
        details: list[str] = []
        if missing:
            details.append(f"missing assets: {', '.join(missing)}")
        if extra:
            details.append(f"unexpected assets: {', '.join(str(item) for item in extra)}")
        raise CalculationInputError(f"{name} asset IDs do not match ({'; '.join(details)}).")
    result = tuple(
        _finite_decimal(f"{name}[{asset_id}]", values[asset_id])
        for asset_id in asset_ids
    )
    if require_fully_invested:
        with _calculation_context():
            total = sum(result, Decimal("0"))
            deviation = abs(total - Decimal("1"))
        if deviation > WEIGHT_SUM_TOLERANCE:
            raise CalculationInputError(
                f"{name} must sum to 1 within {WEIGHT_SUM_TOLERANCE}."
            )
    return result


def _return_value(name: str, value: Decimal) -> Decimal:
    result = _finite_decimal(name, value)
    if result < Decimal("-1"):
        raise CalculationInputError(
            f"{name} cannot be less than -1 for a simple return."
        )
    return result


def _positive_integer(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise CalculationInputError(f"{name} must be a positive integer.")
    return value


def _matrix_values(
    values: Sequence[Sequence[Decimal]],
    size: int,
    *,
    name: str = "covariance_matrix",
) -> Matrix:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise CalculationInputError(f"{name} must be supplied as a square matrix.")
    if len(values) != size:
        raise CalculationInputError(f"{name} dimensions must match the asset count.")
    rows: list[tuple[Decimal, ...]] = []
    for row_index, row in enumerate(values):
        if isinstance(row, (str, bytes)) or not isinstance(row, Sequence):
            raise CalculationInputError(f"{name}[{row_index}] must be a sequence.")
        if len(row) != size:
            raise CalculationInputError(f"{name} must be a square matrix.")
        rows.append(
            tuple(
                _finite_decimal(f"{name}[{row_index}][{column_index}]", value)
                for column_index, value in enumerate(row)
            )
        )
    matrix = tuple(rows)
    for row_index in range(size):
        if matrix[row_index][row_index] < 0:
            raise CalculationInputError(
                f"{name} diagonal values cannot be negative."
            )
        for column_index in range(row_index + 1, size):
            if matrix[row_index][column_index] != matrix[column_index][row_index]:
                raise CalculationInputError(f"{name} must be symmetric.")
    return matrix


def _is_positive_semidefinite(matrix: Matrix) -> bool:
    """Classify a symmetric Decimal matrix using exact rational LDL elimination."""
    work = [[Fraction(value) for value in row] for row in matrix]
    size = len(work)
    for pivot_index in range(size):
        pivot = work[pivot_index][pivot_index]
        if pivot < 0:
            return False
        if pivot == 0:
            if any(
                work[pivot_index][column] != 0
                for column in range(pivot_index + 1, size)
            ):
                return False
            continue
        for row_index in range(pivot_index + 1, size):
            for column_index in range(row_index, size):
                updated = (
                    work[row_index][column_index]
                    - work[row_index][pivot_index]
                    * work[pivot_index][column_index]
                    / pivot
                )
                work[row_index][column_index] = updated
                work[column_index][row_index] = updated
    return True


def _fraction_to_decimal(value: Fraction) -> Decimal:
    return Decimal(value.numerator) / Decimal(value.denominator)


def _solve_linear_system(
    matrix: Sequence[Sequence[Decimal]],
    rhs: Sequence[Decimal],
) -> tuple[Decimal, ...]:
    """Solve a small dense system by deterministic partial-pivot Gauss-Jordan."""
    size = len(rhs)
    if size == 0 or len(matrix) != size or any(len(row) != size for row in matrix):
        raise CalculationInputError("Linear system must be non-empty and square.")

    augmented = [
        [
            _finite_decimal(f"linear_system[{row}][{column}]", value)
            for column, value in enumerate(matrix[row])
        ]
        + [_finite_decimal(f"linear_system_rhs[{row}]", rhs[row])]
        for row in range(size)
    ]

    for pivot_column in range(size):
        pivot_row = max(
            range(pivot_column, size),
            key=lambda row: abs(augmented[row][pivot_column]),
        )
        if augmented[pivot_row][pivot_column] == 0:
            raise CalculationInputError(
                "Optimization constraints are singular; no unique solution exists."
            )
        if pivot_row != pivot_column:
            augmented[pivot_column], augmented[pivot_row] = (
                augmented[pivot_row],
                augmented[pivot_column],
            )
        pivot = augmented[pivot_column][pivot_column]
        augmented[pivot_column] = [value / pivot for value in augmented[pivot_column]]

        for row in range(size):
            if row == pivot_column:
                continue
            factor = augmented[row][pivot_column]
            if factor == 0:
                continue
            augmented[row] = [
                value - factor * pivot_value
                for value, pivot_value in zip(
                    augmented[row], augmented[pivot_column], strict=True
                )
            ]

    return tuple(augmented[row][-1] for row in range(size))
