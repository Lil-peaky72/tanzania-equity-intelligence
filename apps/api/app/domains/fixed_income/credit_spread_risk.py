"""Credit-spread sensitivity for explicitly supplied bond cash flows.

The model applies a parallel change to a user-supplied credit spread over a
user-supplied reference yield. It does not estimate default probabilities,
recovery rates, issuer ratings, or a market credit curve.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Sequence

from app.domains.fixed_income.bond_pricing import BondCashFlow, calculate_bond_price
from app.domains.fixed_income.day_count import DayCountConvention
from app.domains.quantitative_finance.cost_of_capital import (
    CalculationInputError,
    _finite_decimal,
)

BASIS_POINT = Decimal("0.0001")
METHOD_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class CreditSpreadScenario:
    """A named parallel credit-spread shock, expressed as a decimal rate."""

    name: str
    spread_change: Decimal


@dataclass(frozen=True, slots=True)
class CreditSpreadScenarioResult:
    name: str
    spread_change: Decimal
    stressed_yield: Decimal
    stressed_dirty_price: Decimal
    price_change: Decimal
    return_on_dirty_price: Decimal


@dataclass(frozen=True, slots=True)
class CreditSpreadRiskResult:
    settlement_date: date
    reference_yield: Decimal
    initial_credit_spread: Decimal
    base_yield: Decimal
    base_dirty_price: Decimal
    cs01: Decimal
    spread_duration: Decimal
    scenarios: tuple[CreditSpreadScenarioResult, ...]
    day_count_convention: DayCountConvention
    method_version: str = METHOD_VERSION


def calculate_credit_spread_risk(
    *,
    settlement_date: date,
    cash_flows: Sequence[BondCashFlow],
    reference_yield: Decimal,
    credit_spread: Decimal,
    convention: DayCountConvention,
    scenarios: Sequence[CreditSpreadScenario] = (),
) -> CreditSpreadRiskResult:
    """Reprice a bond under parallel spread shocks and calculate CS01.

    Yields and spreads are annual decimal rates (e.g. 0.02 = 2%). CS01 is
    the positive currency price loss from a one-basis-point spread widening.
    Spread duration is CS01 / (base price * 1bp), a positive approximation.

    The reference yield is held constant in each spread scenario. This isolates
    spread risk from benchmark interest-rate risk; it is not a full curve model.
    """
    reference = _finite_decimal("reference_yield", reference_yield)
    spread = _finite_decimal("credit_spread", credit_spread)
    if reference <= Decimal("-1"):
        raise CalculationInputError("Reference yield must be greater than -1.")
    if spread <= Decimal("-1"):
        raise CalculationInputError("Credit spread must be greater than -1.")
    base_yield = reference + spread
    if base_yield <= Decimal("-1"):
        raise CalculationInputError("Reference yield plus credit spread must be greater than -1.")

    base = calculate_bond_price(
        settlement_date=settlement_date,
        cash_flows=cash_flows,
        annual_effective_yield=base_yield,
        convention=convention,
    )
    if base.dirty_price <= 0:
        raise CalculationInputError("Base dirty price must be greater than zero.")

    bumped = calculate_bond_price(
        settlement_date=settlement_date,
        cash_flows=cash_flows,
        annual_effective_yield=base_yield + BASIS_POINT,
        convention=convention,
    )
    cs01 = base.dirty_price - bumped.dirty_price
    if cs01 < 0:
        raise CalculationInputError("CS01 calculation produced an unexpected negative loss.")
    spread_duration = cs01 / (base.dirty_price * BASIS_POINT)

    if len(scenarios) > 100:
        raise CalculationInputError("No more than 100 spread scenarios may be evaluated.")
    names: set[str] = set()
    results: list[CreditSpreadScenarioResult] = []
    for index, scenario in enumerate(scenarios):
        if not isinstance(scenario, CreditSpreadScenario):
            raise CalculationInputError(f"scenarios[{index}] must be a CreditSpreadScenario.")
        if not isinstance(scenario.name, str) or not scenario.name.strip():
            raise CalculationInputError(f"scenarios[{index}].name must be non-empty.")
        name = scenario.name.strip()
        if name in names:
            raise CalculationInputError("Scenario names must be unique.")
        names.add(name)
        shock = _finite_decimal(f"scenarios[{index}].spread_change", scenario.spread_change)
        stressed_yield = base_yield + shock
        if stressed_yield <= Decimal("-1"):
            raise CalculationInputError(
                f"Scenario '{name}' produces a yield at or below -100%."
            )
        stressed = calculate_bond_price(
            settlement_date=settlement_date,
            cash_flows=cash_flows,
            annual_effective_yield=stressed_yield,
            convention=convention,
        )
        price_change = stressed.dirty_price - base.dirty_price
        results.append(CreditSpreadScenarioResult(
            name=name,
            spread_change=shock,
            stressed_yield=stressed_yield,
            stressed_dirty_price=stressed.dirty_price,
            price_change=price_change,
            return_on_dirty_price=price_change / base.dirty_price,
        ))

    return CreditSpreadRiskResult(
        settlement_date=settlement_date,
        reference_yield=reference,
        initial_credit_spread=spread,
        base_yield=base_yield,
        base_dirty_price=base.dirty_price,
        cs01=cs01,
        spread_duration=spread_duration,
        scenarios=tuple(results),
        day_count_convention=convention,
    )
