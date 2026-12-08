from datetime import date
from decimal import Decimal

import pytest

from app.domains.fixed_income.bond_pricing import BondCashFlow
from app.domains.fixed_income.credit_spread_risk import (
    CreditSpreadScenario,
    calculate_credit_spread_risk,
)
from app.domains.fixed_income.day_count import DayCountConvention
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal
SETTLEMENT = date(2025, 1, 1)
FLOWS = (
    BondCashFlow(date(2026, 1, 1), D("5")),
    BondCashFlow(date(2027, 1, 1), D("5")),
    BondCashFlow(date(2028, 1, 1), D("105")),
)
CONVENTION = DayCountConvention.ACTUAL_365_FIXED


def test_spread_widening_reduces_price_and_tightening_increases_price() -> None:
    result = calculate_credit_spread_risk(
        settlement_date=SETTLEMENT,
        cash_flows=FLOWS,
        reference_yield=D("0.08"),
        credit_spread=D("0.02"),
        convention=CONVENTION,
        scenarios=(
            CreditSpreadScenario("widen-100bp", D("0.01")),
            CreditSpreadScenario("tighten-50bp", D("-0.005")),
        ),
    )
    wider, tighter = result.scenarios
    assert wider.stressed_dirty_price < result.base_dirty_price
    assert wider.price_change < 0
    assert tighter.stressed_dirty_price > result.base_dirty_price
    assert tighter.price_change > 0
    assert wider.stressed_yield == D("0.11")


def test_cs01_is_positive_and_matches_one_basis_point_repricing() -> None:
    result = calculate_credit_spread_risk(
        settlement_date=SETTLEMENT,
        cash_flows=FLOWS,
        reference_yield=D("0.08"),
        credit_spread=D("0.02"),
        convention=CONVENTION,
    )
    assert result.cs01 > 0
    assert result.spread_duration > 0
    assert result.spread_duration == result.cs01 / (result.base_dirty_price * D("0.0001"))


def test_zero_shock_reproduces_base_price() -> None:
    result = calculate_credit_spread_risk(
        settlement_date=SETTLEMENT,
        cash_flows=FLOWS,
        reference_yield=D("0.08"),
        credit_spread=D("0.02"),
        convention=CONVENTION,
        scenarios=(CreditSpreadScenario("unchanged", D("0")),),
    )
    assert result.scenarios[0].stressed_dirty_price == result.base_dirty_price
    assert result.scenarios[0].price_change == 0
    assert result.scenarios[0].return_on_dirty_price == 0


@pytest.mark.parametrize("field,value", [
    ("reference_yield", D("-1.03")),
    ("credit_spread", D("-1")),
])
def test_invalid_base_yield_is_rejected(field, value) -> None:
    kwargs = {
        "settlement_date": SETTLEMENT,
        "cash_flows": FLOWS,
        "reference_yield": D("0.08"),
        "credit_spread": D("0.02"),
        "convention": CONVENTION,
    }
    kwargs[field] = value
    with pytest.raises(CalculationInputError):
        calculate_credit_spread_risk(**kwargs)


def test_scenario_at_or_below_minus_one_hundred_percent_is_rejected() -> None:
    with pytest.raises(CalculationInputError, match="at or below -100%"):
        calculate_credit_spread_risk(
            settlement_date=SETTLEMENT,
            cash_flows=FLOWS,
            reference_yield=D("0.08"),
            credit_spread=D("0.02"),
            convention=CONVENTION,
            scenarios=(CreditSpreadScenario("invalid", D("-1.11")),),
        )


def test_duplicate_or_blank_scenario_names_are_rejected() -> None:
    common = dict(
        settlement_date=SETTLEMENT, cash_flows=FLOWS,
        reference_yield=D("0.08"), credit_spread=D("0.02"),
        convention=CONVENTION,
    )
    with pytest.raises(CalculationInputError, match="unique"):
        calculate_credit_spread_risk(
            **common,
            scenarios=(CreditSpreadScenario("stress", D("0.01")), CreditSpreadScenario("stress", D("0.02"))),
        )
    with pytest.raises(CalculationInputError, match="non-empty"):
        calculate_credit_spread_risk(
            **common, scenarios=(CreditSpreadScenario("  ", D("0.01")),),
        )


def test_non_finite_spread_shock_is_rejected() -> None:
    with pytest.raises(CalculationInputError):
        calculate_credit_spread_risk(
            settlement_date=SETTLEMENT,
            cash_flows=FLOWS,
            reference_yield=D("0.08"),
            credit_spread=D("0.02"),
            convention=CONVENTION,
            scenarios=(CreditSpreadScenario("nan", D("NaN")),),
        )
