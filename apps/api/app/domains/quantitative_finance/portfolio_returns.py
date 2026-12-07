"""Simple-return calculations and explicit date alignment for portfolios."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from ._portfolio_common import (
    METHOD_VERSION,
    PortfolioWeights,
    _asset_ids,
    _calculation_context,
    _mapping_values,
    _positive_integer,
    _return_value,
)
from .cost_of_capital import CalculationInputError


class ReturnAlignmentPolicy(StrEnum):
    REQUIRE_COMPLETE = "require_complete"
    COMMON_DATES = "common_dates"


class ReturnMeasure(StrEnum):
    CUMULATIVE = "cumulative"
    GEOMETRIC_MEAN = "geometric_mean"
    ANNUALISED = "annualised"


@dataclass(frozen=True, slots=True)
class ReturnObservation:
    observation_date: date
    value: Decimal | None


@dataclass(frozen=True, slots=True)
class AssetReturnSeries:
    asset_id: str
    observations: tuple[ReturnObservation, ...]


@dataclass(frozen=True, slots=True)
class PortfolioPeriodReturnResult:
    asset_ids: tuple[str, ...]
    weights: PortfolioWeights
    asset_returns: tuple[tuple[str, Decimal], ...]
    portfolio_return: Decimal
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class DatedPortfolioReturnsResult:
    asset_ids: tuple[str, ...]
    weights: PortfolioWeights
    observation_dates: tuple[date, ...]
    period_returns: tuple[Decimal, ...]
    dropped_dates: tuple[date, ...]
    alignment_policy: ReturnAlignmentPolicy
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class ReturnScalarResult:
    value: Decimal
    observation_count: int
    measure: ReturnMeasure
    periods_per_year: int | None = None
    method_version: str = METHOD_VERSION


def calculate_weighted_portfolio_return(
    *,
    weights: Mapping[str, Decimal],
    asset_returns: Mapping[str, Decimal],
) -> PortfolioPeriodReturnResult:
    """Calculate the arithmetic simple return, sum_i(weight_i * return_i).

    The supplied weights must sum to one. Negative weights are allowed and
    represent short positions; gross leverage is not capped by this method.
    """
    if not isinstance(asset_returns, Mapping) or not asset_returns:
        raise CalculationInputError("asset_returns must be a non-empty asset-ID mapping.")
    asset_ids = _asset_ids(tuple(asset_returns), name="asset_returns")
    ordered_weights = _mapping_values(
        weights,
        asset_ids,
        name="weights",
        require_fully_invested=True,
    )
    returns = tuple(
        _return_value(f"asset_returns[{asset_id}]", asset_returns[asset_id])
        for asset_id in asset_ids
    )
    with _calculation_context():
        portfolio_return = sum(
            (weight * value for weight, value in zip(ordered_weights, returns, strict=True)),
            Decimal("0"),
        )
    return PortfolioPeriodReturnResult(
        asset_ids=asset_ids,
        weights=tuple(zip(asset_ids, ordered_weights, strict=True)),
        asset_returns=tuple(zip(asset_ids, returns, strict=True)),
        portfolio_return=portfolio_return,
    )


def calculate_arithmetic_portfolio_return(
    *,
    weights: Mapping[str, Decimal],
    asset_returns: Mapping[str, Decimal],
) -> PortfolioPeriodReturnResult:
    """Alias for the weighted arithmetic simple-return calculation."""
    return calculate_weighted_portfolio_return(
        weights=weights,
        asset_returns=asset_returns,
    )


def calculate_dated_portfolio_returns(
    *,
    weights: Mapping[str, Decimal],
    asset_series: Sequence[AssetReturnSeries],
    alignment_policy: ReturnAlignmentPolicy = ReturnAlignmentPolicy.REQUIRE_COMPLETE,
) -> DatedPortfolioReturnsResult:
    """Apply static fully-invested weights to explicitly aligned simple returns.

    REQUIRE_COMPLETE rejects any date missing from an asset calendar or marked
    missing. COMMON_DATES keeps only dates with a reported value for every
    asset. Weights are not re-scaled on incomplete dates.
    """
    if not isinstance(alignment_policy, ReturnAlignmentPolicy):
        raise CalculationInputError(
            "alignment_policy must be a ReturnAlignmentPolicy."
        )
    series_maps = _series_maps(asset_series)
    asset_ids = tuple(series_maps)
    ordered_weights = _mapping_values(
        weights,
        asset_ids,
        name="weights",
        require_fully_invested=True,
    )
    all_dates = set().union(*(set(values) for values in series_maps.values()))
    valid_dates = set.intersection(
        *(
            {observation_date for observation_date, value in values.items() if value is not None}
            for values in series_maps.values()
        )
    )
    dropped_dates = tuple(sorted(all_dates - valid_dates))
    if alignment_policy is ReturnAlignmentPolicy.REQUIRE_COMPLETE and dropped_dates:
        raise CalculationInputError(
            "Return series contain missing or non-common observation dates; "
            "select COMMON_DATES explicitly to omit incomplete dates."
        )
    observation_dates = tuple(sorted(valid_dates))
    if not observation_dates:
        raise CalculationInputError("No complete dates are available for portfolio returns.")

    returns: list[Decimal] = []
    with _calculation_context():
        for observation_date in observation_dates:
            weighted_values: list[Decimal] = []
            for asset_id, weight in zip(asset_ids, ordered_weights, strict=True):
                observation = series_maps[asset_id][observation_date]
                if observation is None:
                    raise CalculationInputError(
                        "A missing return reached the aligned portfolio calculation."
                    )
                weighted_values.append(weight * observation)
            period_return = sum(weighted_values, Decimal("0"))
            returns.append(period_return)
    return DatedPortfolioReturnsResult(
        asset_ids=asset_ids,
        weights=tuple(zip(asset_ids, ordered_weights, strict=True)),
        observation_dates=observation_dates,
        period_returns=tuple(returns),
        dropped_dates=dropped_dates,
        alignment_policy=alignment_policy,
    )


def calculate_cumulative_return(
    returns: Sequence[Decimal],
) -> ReturnScalarResult:
    """Calculate compounded cumulative simple return over the supplied periods."""
    values = _validated_returns(returns, name="returns")
    with _calculation_context():
        wealth = _terminal_wealth(values)
    return ReturnScalarResult(
        value=wealth - Decimal("1"),
        observation_count=len(values),
        measure=ReturnMeasure.CUMULATIVE,
    )


def calculate_geometric_mean_return(
    returns: Sequence[Decimal],
) -> ReturnScalarResult:
    """Calculate the per-observation geometric mean of simple returns."""
    values = _validated_returns(returns, name="returns")
    with _calculation_context():
        wealth = _terminal_wealth(values)
        mean = Decimal("-1") if wealth == 0 else (wealth.ln() / Decimal(len(values))).exp() - 1
    return ReturnScalarResult(
        value=mean,
        observation_count=len(values),
        measure=ReturnMeasure.GEOMETRIC_MEAN,
    )


def calculate_annualised_return(
    returns: Sequence[Decimal],
    *,
    periods_per_year: int,
) -> ReturnScalarResult:
    """Compound the observed return over an explicitly stated annual frequency."""
    values = _validated_returns(returns, name="returns")
    frequency = _positive_integer("periods_per_year", periods_per_year)
    with _calculation_context():
        wealth = _terminal_wealth(values)
        exponent = Decimal(frequency) / Decimal(len(values))
        annualised = (
            Decimal("-1")
            if wealth == 0
            else (wealth.ln() * exponent).exp() - Decimal("1")
        )
    return ReturnScalarResult(
        value=annualised,
        observation_count=len(values),
        measure=ReturnMeasure.ANNUALISED,
        periods_per_year=frequency,
    )


def _validated_returns(
    returns: Sequence[Decimal], *, name: str
) -> tuple[Decimal, ...]:
    if isinstance(returns, (str, bytes)) or not isinstance(returns, Sequence):
        raise CalculationInputError(f"{name} must be supplied as a sequence of Decimals.")
    if not returns:
        raise CalculationInputError(f"{name} must contain at least one observation.")
    return tuple(
        _return_value(f"{name}[{index}]", value)
        for index, value in enumerate(returns)
    )


def _terminal_wealth(returns: tuple[Decimal, ...]) -> Decimal:
    wealth = Decimal("1")
    for value in returns:
        wealth *= Decimal("1") + value
    return wealth


def _series_maps(
    asset_series: Sequence[AssetReturnSeries],
) -> dict[str, dict[date, Decimal | None]]:
    if isinstance(asset_series, (str, bytes)) or not isinstance(asset_series, Sequence):
        raise CalculationInputError("asset_series must be a non-empty sequence.")
    if not asset_series:
        raise CalculationInputError("At least one asset return series is required.")

    maps: dict[str, dict[date, Decimal | None]] = {}
    for series_index, series in enumerate(asset_series):
        if not isinstance(series, AssetReturnSeries):
            raise CalculationInputError(
                f"asset_series[{series_index}] must be an AssetReturnSeries."
            )
        asset_id = _asset_ids((series.asset_id,), name=f"asset_series[{series_index}].asset_id")[0]
        if asset_id in maps:
            raise CalculationInputError("asset_series must not contain duplicate asset IDs.")
        if isinstance(series.observations, (str, bytes)) or not isinstance(
            series.observations, Sequence
        ):
            raise CalculationInputError(
                f"asset_series[{series_index}].observations must be a sequence."
            )
        observations: dict[date, Decimal | None] = {}
        for observation_index, observation in enumerate(series.observations):
            if not isinstance(observation, ReturnObservation):
                raise CalculationInputError(
                    f"asset_series[{series_index}].observations[{observation_index}] "
                    "must be a ReturnObservation."
                )
            observation_date = observation.observation_date
            if (
                not isinstance(observation_date, date)
                or isinstance(observation_date, datetime)
            ):
                raise CalculationInputError(
                    "Return observation dates must be datetime.date values, not timestamps."
                )
            if observation_date in observations:
                raise CalculationInputError(
                    f"asset_series[{series_index}] has a duplicate observation date."
                )
            observations[observation_date] = (
                None
                if observation.value is None
                else _return_value(
                    f"asset_series[{series_index}].observations[{observation_index}].value",
                    observation.value,
                )
            )
        maps[asset_id] = observations
    return maps
