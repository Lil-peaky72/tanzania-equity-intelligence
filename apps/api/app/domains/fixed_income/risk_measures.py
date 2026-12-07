"""Duration, convexity, and DV01 for explicit positive bond cash flows.

Measures use the annual-effective yield convention implemented by bond_pricing.
Duration is in years, convexity in years squared, and DV01 is a currency amount
for a one-basis-point upward yield move.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Sequence

from app.domains.fixed_income.bond_pricing import BondCashFlow, calculate_bond_price
from app.domains.fixed_income.day_count import DayCountConvention
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError, _finite_decimal

BASIS_POINT = Decimal("0.0001")
METHOD_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class BondRiskMeasuresResult:
    settlement_date: date
    annual_effective_yield: Decimal
    dirty_price: Decimal
    macaulay_duration: Decimal
    modified_duration: Decimal
    convexity: Decimal
    dv01: Decimal
    day_count_convention: DayCountConvention
    method_version: str = METHOD_VERSION


def calculate_bond_risk_measures(
    *,
    settlement_date: date,
    cash_flows: Sequence[BondCashFlow],
    annual_effective_yield: Decimal,
    convention: DayCountConvention,
) -> BondRiskMeasuresResult:
    """Calculate Macaulay duration, modified duration, convexity, and exact DV01.

    For annual-effective yield y and year fraction t:
      Macaulay duration = Σ(t × PV) / Price
      Modified duration = Macaulay duration / (1 + y)
      Convexity = Σ(t × (t + 1) × PV) / (Price × (1 + y)²)

    DV01 is the exact positive currency price decline when yield increases by
    one basis point, repriced using the same explicit cash-flow schedule.
    """
    yield_rate = _finite_decimal("annual_effective_yield", annual_effective_yield)
    if yield_rate <= Decimal("-1"):
        raise CalculationInputError("Annual effective yield must be greater than -1.")

    base = calculate_bond_price(
        settlement_date=settlement_date,
        cash_flows=cash_flows,
        annual_effective_yield=yield_rate,
        convention=convention,
    )
    price = base.dirty_price
    if price <= 0:
        raise CalculationInputError("Bond price must be greater than zero.")

    weighted_time = Decimal("0")
    weighted_convexity = Decimal("0")
    for flow in base.discounted_cash_flows:
        weighted_time += flow.year_fraction * flow.present_value
        weighted_convexity += (
            flow.year_fraction
            * (flow.year_fraction + Decimal("1"))
            * flow.present_value
        )

    macaulay = weighted_time / price
    one_plus_yield = Decimal("1") + yield_rate
    modified = macaulay / one_plus_yield
    convexity = weighted_convexity / (price * one_plus_yield * one_plus_yield)

    bumped = calculate_bond_price(
        settlement_date=settlement_date,
        cash_flows=cash_flows,
        annual_effective_yield=yield_rate + BASIS_POINT,
        convention=convention,
    )
    dv01 = price - bumped.dirty_price

    return BondRiskMeasuresResult(
        settlement_date=settlement_date,
        annual_effective_yield=yield_rate,
        dirty_price=price,
        macaulay_duration=macaulay,
        modified_duration=modified,
        convexity=convexity,
        dv01=dv01,
        day_count_convention=convention,
    )
