"""Cash-flow-neutral time-weighted portfolio performance.

Each input is a holding period bounded by a valuation immediately before
beginning-of-period inflows and at the end of the period after end-of-period
outflows. Mid-period external flows require a new valuation boundary and a
separate holding period; they must not be approximated silently.
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from ._portfolio_common import METHOD_VERSION, _calculation_context
from .cost_of_capital import CalculationInputError, _finite_decimal


@dataclass(frozen=True, slots=True)
class TimeWeightedPeriod:
    """One cash-flow-bounded holding period, in a single reporting currency."""

    period_end: date
    beginning_market_value: Decimal
    ending_market_value: Decimal
    external_inflows_at_start: Decimal = Decimal("0")
    external_outflows_at_end: Decimal = Decimal("0")


@dataclass(frozen=True, slots=True)
class TimeWeightedReturnResult:
    """Period returns and their geometrically linked cumulative performance."""

    period_ends: tuple[date, ...]
    period_returns: tuple[Decimal, ...]
    cumulative_return: Decimal
    observation_count: int
    method_version: str = METHOD_VERSION


def calculate_time_weighted_return(
    periods: tuple[TimeWeightedPeriod, ...] | list[TimeWeightedPeriod],
) -> TimeWeightedReturnResult:
    """Calculate linked time-weighted return with explicit flow timing.

    For each holding period: 1 + r = (ending value + end outflows) /
    (beginning value + beginning inflows). Period returns are geometrically
    linked. Mid-period flows require a new valuation boundary.
    """
    if isinstance(periods, (str, bytes)) or not isinstance(periods, (tuple, list)):
        raise CalculationInputError("periods must be a non-empty sequence of TimeWeightedPeriod.")
    if not periods:
        raise CalculationInputError("At least one time-weighted holding period is required.")

    validated = []
    previous_date = None
    for index, period in enumerate(periods):
        if not isinstance(period, TimeWeightedPeriod):
            raise CalculationInputError(f"periods[{index}] must be a TimeWeightedPeriod.")
        period_date = period.period_end
        if not isinstance(period_date, date) or isinstance(period_date, datetime):
            raise CalculationInputError(f"periods[{index}].period_end must be a date.")
        if previous_date is not None and period_date <= previous_date:
            raise CalculationInputError("period_end dates must be strictly increasing.")
        previous_date = period_date

        values = []
        for field_name in ("beginning_market_value", "ending_market_value",
                           "external_inflows_at_start", "external_outflows_at_end"):
            value = _finite_decimal(f"periods[{index}].{field_name}", getattr(period, field_name))
            if value < 0:
                raise CalculationInputError(f"periods[{index}].{field_name} cannot be negative.")
            values.append(value)
        beginning, ending, inflows, outflows = values
        if beginning + inflows <= 0:
            raise CalculationInputError(
                f"periods[{index}] must have positive beginning value plus beginning inflows."
            )
        validated.append((period_date, beginning, ending, inflows, outflows))

    returns = []
    with _calculation_context():
        cumulative_wealth = Decimal("1")
        for _, beginning, ending, inflows, outflows in validated:
            period_return = ((ending + outflows) / (beginning + inflows)) - Decimal("1")
            if period_return < Decimal("-1"):
                raise CalculationInputError("A time-weighted simple return cannot be below -1.")
            returns.append(period_return)
            cumulative_wealth *= Decimal("1") + period_return

    return TimeWeightedReturnResult(
        period_ends=tuple(item[0] for item in validated),
        period_returns=tuple(returns),
        cumulative_return=cumulative_wealth - Decimal("1"),
        observation_count=len(returns),
    )
