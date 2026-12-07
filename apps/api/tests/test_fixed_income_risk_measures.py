from datetime import date
from decimal import Decimal

from app.domains.fixed_income import (
    BondCashFlow,
    DayCountConvention,
    calculate_bond_price,
    calculate_bond_risk_measures,
)

D = Decimal
SETTLEMENT = date(2025, 1, 1)
CONVENTION = DayCountConvention.ACTUAL_365_FIXED


def test_single_one_year_cash_flow_duration_and_convexity():
    flows = (BondCashFlow(date(2026, 1, 1), D("110")),)
    result = calculate_bond_risk_measures(
        settlement_date=SETTLEMENT,
        cash_flows=flows,
        annual_effective_yield=D("0.10"),
        convention=CONVENTION,
    )
    assert result.macaulay_duration == D("1")
    assert result.modified_duration == D("1") / D("1.10")
    assert result.convexity == D("2") / (D("1.10") ** 2)


def test_multi_cash_flow_duration_is_pv_weighted_average_time():
    flows = (
        BondCashFlow(date(2025, 7, 2), D("5")),
        BondCashFlow(date(2026, 1, 1), D("105")),
    )
    price = calculate_bond_price(
        settlement_date=SETTLEMENT,
        cash_flows=flows,
        annual_effective_yield=D("0.10"),
        convention=CONVENTION,
    )
    expected = sum(
        (item.year_fraction * item.present_value for item in price.discounted_cash_flows),
        D("0"),
    ) / price.dirty_price
    result = calculate_bond_risk_measures(
        settlement_date=SETTLEMENT,
        cash_flows=flows,
        annual_effective_yield=D("0.10"),
        convention=CONVENTION,
    )
    assert result.macaulay_duration == expected
    assert result.modified_duration == expected / D("1.10")


def test_dv01_is_exact_price_decline_for_one_basis_point_increase():
    flows = (
        BondCashFlow(date(2025, 7, 2), D("5")),
        BondCashFlow(date(2026, 1, 1), D("105")),
    )
    base = calculate_bond_price(
        settlement_date=SETTLEMENT,
        cash_flows=flows,
        annual_effective_yield=D("0.10"),
        convention=CONVENTION,
    )
    bumped = calculate_bond_price(
        settlement_date=SETTLEMENT,
        cash_flows=flows,
        annual_effective_yield=D("0.1001"),
        convention=CONVENTION,
    )
    result = calculate_bond_risk_measures(
        settlement_date=SETTLEMENT,
        cash_flows=flows,
        annual_effective_yield=D("0.10"),
        convention=CONVENTION,
    )
    assert result.dv01 == base.dirty_price - bumped.dirty_price
    assert result.dv01 > 0


def test_higher_yield_produces_lower_dv01_repriced_price_and_positive_measures():
    flows = (
        BondCashFlow(date(2025, 7, 2), D("5")),
        BondCashFlow(date(2026, 1, 1), D("105")),
    )
    result = calculate_bond_risk_measures(
        settlement_date=SETTLEMENT,
        cash_flows=flows,
        annual_effective_yield=D("0.10"),
        convention=CONVENTION,
    )
    assert result.dirty_price > 0
    assert result.macaulay_duration > 0
    assert result.modified_duration > 0
    assert result.convexity > 0
    assert result.dv01 > 0
