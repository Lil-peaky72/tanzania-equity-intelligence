"""Dated money-weighted portfolio return (XIRR) using an explicit 365-day basis."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Sequence

from ._portfolio_common import METHOD_VERSION, _calculation_context
from .cost_of_capital import CalculationInputError, _finite_decimal

_ZERO = Decimal("0")
_ONE = Decimal("1")
_DAY_COUNT = Decimal("365")
_RATE_TOLERANCE = Decimal("1e-30")
_MAX_ITERATIONS = 512


@dataclass(frozen=True, slots=True)
class DatedCashFlow:
    """Investor-perspective cash flow: contributions negative, proceeds positive."""

    flow_date: date
    amount: Decimal


@dataclass(frozen=True, slots=True)
class MoneyWeightedReturnResult:
    """Annualized XIRR and de-annualized since-inception return."""

    annualized_xirr: Decimal
    since_inception_return: Decimal
    elapsed_days: int
    cash_flow_count: int
    day_count_basis: int = 365
    method_version: str = METHOD_VERSION


def calculate_money_weighted_return(
    cash_flows: Sequence[DatedCashFlow],
) -> MoneyWeightedReturnResult:
    """Calculate annualized XIRR and cumulative since-inception return.

    Cash flows use the investor perspective: contributions are negative,
    distributions and terminal portfolio value are positive. The final dated
    net cash flow must be positive and represents terminal proceeds/value.
    Uses actual calendar days divided by 365 (not leap-year actual/actual).

    To avoid silently selecting one of several possible IRR roots, this
    implementation supports conventional cash-flow series with exactly one
    sign transition after same-day flows are aggregated. Non-conventional
    series fail closed and require a separately reviewed method.
    """
    if isinstance(cash_flows, (str, bytes)) or not isinstance(cash_flows, Sequence):
        raise CalculationInputError("cash_flows must be a non-empty sequence.")
    if len(cash_flows) < 2:
        raise CalculationInputError("At least two dated cash flows are required.")

    aggregated: dict[date, Decimal] = {}
    for index, flow in enumerate(cash_flows):
        if not isinstance(flow, DatedCashFlow):
            raise CalculationInputError(f"cash_flows[{index}] must be a DatedCashFlow.")
        flow_date = flow.flow_date
        if not isinstance(flow_date, date) or isinstance(flow_date, datetime):
            raise CalculationInputError(f"cash_flows[{index}].flow_date must be a date.")
        amount = _finite_decimal(f"cash_flows[{index}].amount", flow.amount)
        aggregated[flow_date] = aggregated.get(flow_date, _ZERO) + amount

    dated = tuple((day, amount) for day, amount in sorted(aggregated.items()) if amount != 0)
    if len(dated) < 2:
        raise CalculationInputError("At least two non-zero dated cash flows are required.")
    if dated[0][1] >= 0:
        raise CalculationInputError("The first net cash flow must be a negative investment.")
    if dated[-1][1] <= 0:
        raise CalculationInputError("The final net cash flow must be positive terminal proceeds/value.")
    signs = [amount > 0 for _, amount in dated]
    transitions = sum(left != right for left, right in zip(signs, signs[1:]))
    if transitions != 1:
        raise CalculationInputError(
            "Cash flows must have exactly one sign transition; multiple-root cases are unsupported."
        )

    start_date, end_date = dated[0][0], dated[-1][0]
    elapsed_days = (end_date - start_date).days
    if elapsed_days <= 0:
        raise CalculationInputError("Cash flows must span at least one calendar day.")

    with _calculation_context():
        timed = tuple(
            (Decimal((flow_date - start_date).days) / _DAY_COUNT, amount)
            for flow_date, amount in dated
        )

        def npv(rate: Decimal) -> Decimal:
            base = _ONE + rate
            if base <= 0:
                raise CalculationInputError("XIRR trial rate must be greater than -1.")
            return sum((amount / (base ** year_fraction) for year_fraction, amount in timed), _ZERO)

        lower = Decimal("-0.99999999999999999999999999999999999999999999999999")
        upper = _ONE
        lower_value = npv(lower)
        upper_value = npv(upper)
        while lower_value * upper_value > 0 and upper < Decimal("1000000"):
            upper = upper * Decimal("2") + _ONE
            upper_value = npv(upper)
        if lower_value == 0:
            root = lower
        elif upper_value == 0:
            root = upper
        elif lower_value * upper_value > 0:
            raise CalculationInputError("Could not bracket a valid XIRR root in the supported rate range.")
        else:
            root = None
            for _ in range(_MAX_ITERATIONS):
                midpoint = (lower + upper) / Decimal("2")
                midpoint_value = npv(midpoint)
                if midpoint_value == 0 or abs(upper - lower) <= _RATE_TOLERANCE:
                    root = midpoint
                    break
                if lower_value * midpoint_value > 0:
                    lower, lower_value = midpoint, midpoint_value
                else:
                    upper, upper_value = midpoint, midpoint_value
            if root is None:
                root = (lower + upper) / Decimal("2")

        since_inception = ((_ONE + root) ** (Decimal(elapsed_days) / _DAY_COUNT)) - _ONE

    return MoneyWeightedReturnResult(
        annualized_xirr=root,
        since_inception_return=since_inception,
        elapsed_days=elapsed_days,
        cash_flow_count=len(dated),
    )
