"""Explicit-cash-flow bond pricing and annual-effective YTM calculations.

All cash flows are currency amounts. Yield is an annual effective rate, so
discounting uses (1 + yield) ** year_fraction(settlement, cash-flow date).
Cash-flow dates and the day-count convention must be supplied explicitly.
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Sequence

from app.domains.quantitative_finance.cost_of_capital import (
    CalculationInputError,
    _finite_decimal,
)
from app.domains.fixed_income.day_count import DayCountConvention, year_fraction

METHOD_VERSION = "1.0.0"
DEFAULT_YIELD_TOLERANCE = Decimal("1e-20")
DEFAULT_MAX_ITERATIONS = 256


@dataclass(frozen=True, slots=True)
class BondCashFlow:
    payment_date: date
    amount: Decimal


@dataclass(frozen=True, slots=True)
class DiscountedCashFlow:
    payment_date: date
    amount: Decimal
    year_fraction: Decimal
    present_value: Decimal


@dataclass(frozen=True, slots=True)
class BondPriceResult:
    settlement_date: date
    annual_effective_yield: Decimal
    day_count_convention: DayCountConvention
    dirty_price: Decimal
    discounted_cash_flows: tuple[DiscountedCashFlow, ...]
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class YieldToMaturityResult:
    settlement_date: date
    dirty_price: Decimal
    annual_effective_yield: Decimal
    day_count_convention: DayCountConvention
    repriced_dirty_price: Decimal
    iterations: int
    price_residual: Decimal
    method_version: str = METHOD_VERSION


def calculate_bond_price(
    *,
    settlement_date: date,
    cash_flows: Sequence[BondCashFlow],
    annual_effective_yield: Decimal,
    convention: DayCountConvention,
) -> BondPriceResult:
    """Present-value explicit future cash flows using an annual-effective yield.

    The yield must be greater than -100%. Cash flows must be strictly positive,
    strictly date-ordered, and dated after settlement. This restriction ensures
    a unique monotonic YTM solution; redemption and coupon amounts are supplied
    by the caller rather than generated from assumed bond terms.
    """
    _validate_settlement_date(settlement_date)
    yield_rate = _finite_decimal("annual_effective_yield", annual_effective_yield)
    if yield_rate <= Decimal("-1"):
        raise CalculationInputError("Annual effective yield must be greater than -1.")
    _validate_convention(convention)
    flows = _validate_cash_flows(settlement_date, cash_flows)

    discounted: list[DiscountedCashFlow] = []
    total = Decimal("0")
    for flow in flows:
        time = year_fraction(settlement_date, flow.payment_date, convention)
        discount_factor = (Decimal("1") + yield_rate) ** time
        present_value = flow.amount / discount_factor
        discounted.append(
            DiscountedCashFlow(
                payment_date=flow.payment_date,
                amount=flow.amount,
                year_fraction=time,
                present_value=present_value,
            )
        )
        total += present_value

    return BondPriceResult(
        settlement_date=settlement_date,
        annual_effective_yield=yield_rate,
        day_count_convention=convention,
        dirty_price=total,
        discounted_cash_flows=tuple(discounted),
    )


def solve_yield_to_maturity(
    *,
    settlement_date: date,
    cash_flows: Sequence[BondCashFlow],
    dirty_price: Decimal,
    convention: DayCountConvention,
    price_tolerance: Decimal = DEFAULT_YIELD_TOLERANCE,
    max_iterations: int = DEFAULT_MAX_ITERATIONS,
) -> YieldToMaturityResult:
    """Solve annual-effective YTM by bracketed bisection.

    The target is a dirty (invoice) price in the same currency units as the
    cash flows. All cash flows must be positive and future-dated. The search
    interval is greater than -100% and expands its upper bound as needed.
    """
    target = _finite_decimal("dirty_price", dirty_price)
    tolerance = _finite_decimal("price_tolerance", price_tolerance)
    if target <= 0:
        raise CalculationInputError("Dirty price must be greater than zero.")
    if tolerance <= 0:
        raise CalculationInputError("Price tolerance must be greater than zero.")
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int) or max_iterations < 1:
        raise CalculationInputError("max_iterations must be a positive integer.")

    _validate_settlement_date(settlement_date)
    _validate_convention(convention)
    flows = _validate_cash_flows(settlement_date, cash_flows)

    def price_at(rate: Decimal) -> Decimal:
        total = Decimal("0")
        for flow in flows:
            time = year_fraction(settlement_date, flow.payment_date, convention)
            total += flow.amount / ((Decimal("1") + rate) ** time)
        return total

    lower = Decimal("-1") + Decimal("1e-24")
    lower_price = price_at(lower)
    if lower_price < target:
        raise CalculationInputError(
            "Dirty price is outside the supported YTM search range near -100%."
        )

    upper = Decimal("1")
    upper_price = price_at(upper)
    while upper_price > target and upper < Decimal("1e12"):
        upper *= Decimal("2")
        upper_price = price_at(upper)
    if upper_price > target:
        raise CalculationInputError("Unable to bracket YTM within the supported range.")

    midpoint = (lower + upper) / Decimal("2")
    repriced = price_at(midpoint)
    for iteration in range(1, max_iterations + 1):
        midpoint = (lower + upper) / Decimal("2")
        repriced = price_at(midpoint)
        residual = repriced - target
        if abs(residual) <= tolerance:
            return YieldToMaturityResult(
                settlement_date=settlement_date,
                dirty_price=target,
                annual_effective_yield=midpoint,
                day_count_convention=convention,
                repriced_dirty_price=repriced,
                iterations=iteration,
                price_residual=residual,
            )
        if residual > 0:
            lower = midpoint
        else:
            upper = midpoint
        if upper - lower <= Decimal("1e-24"):
            break

    midpoint = (lower + upper) / Decimal("2")
    repriced = price_at(midpoint)
    residual = repriced - target
    if abs(residual) <= tolerance:
        return YieldToMaturityResult(
            settlement_date=settlement_date,
            dirty_price=target,
            annual_effective_yield=midpoint,
            day_count_convention=convention,
            repriced_dirty_price=repriced,
            iterations=max_iterations,
            price_residual=residual,
        )
    raise CalculationInputError(
        "YTM solver did not reach the requested price tolerance; "
        "increase max_iterations or relax price_tolerance."
    )


def _validate_settlement_date(value: date) -> None:
    if not isinstance(value, date) or isinstance(value, datetime):
        raise CalculationInputError("settlement_date must be a datetime.date value.")


def _validate_convention(value: DayCountConvention) -> None:
    if not isinstance(value, DayCountConvention):
        raise CalculationInputError("convention must be a DayCountConvention.")


def _validate_cash_flows(
    settlement_date: date, cash_flows: Sequence[BondCashFlow]
) -> tuple[BondCashFlow, ...]:
    if isinstance(cash_flows, (str, bytes)) or not isinstance(cash_flows, Sequence):
        raise CalculationInputError("cash_flows must be a non-empty sequence.")
    if not cash_flows:
        raise CalculationInputError("At least one cash flow is required.")

    validated: list[BondCashFlow] = []
    previous_date = settlement_date
    for index, flow in enumerate(cash_flows):
        if not isinstance(flow, BondCashFlow):
            raise CalculationInputError(f"cash_flows[{index}] must be a BondCashFlow.")
        if (
            not isinstance(flow.payment_date, date)
            or isinstance(flow.payment_date, datetime)
        ):
            raise CalculationInputError(
                f"cash_flows[{index}].payment_date must be a datetime.date value."
            )
        amount = _finite_decimal(f"cash_flows[{index}].amount", flow.amount)
        if flow.payment_date <= previous_date:
            raise CalculationInputError(
                "Cash-flow dates must be strictly increasing and after settlement."
            )
        if amount <= 0:
            raise CalculationInputError("Every cash-flow amount must be greater than zero.")
        validated.append(BondCashFlow(payment_date=flow.payment_date, amount=amount))
        previous_date = flow.payment_date
    return tuple(validated)
