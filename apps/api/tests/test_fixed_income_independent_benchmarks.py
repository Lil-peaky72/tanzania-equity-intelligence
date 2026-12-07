"""Independent numerical cross-checks for TEI's annual-effective bond engine."""
from datetime import date
from decimal import Decimal, localcontext

from app.domains.fixed_income import (
    BondCashFlow,
    DayCountConvention,
    calculate_bond_price,
    calculate_bond_risk_measures,
)

D = Decimal
SETTLEMENT = date(2025, 1, 15)
CONVENTION = DayCountConvention.ACTUAL_365_FIXED
FLOWS = (
    BondCashFlow(date(2025, 7, 15), D("4.25")),
    BondCashFlow(date(2026, 1, 15), D("4.25")),
    BondCashFlow(date(2026, 7, 15), D("4.25")),
    BondCashFlow(date(2027, 1, 15), D("104.25")),
)


def _price(yield_rate: Decimal) -> Decimal:
    return calculate_bond_price(
        settlement_date=SETTLEMENT,
        cash_flows=FLOWS,
        annual_effective_yield=yield_rate,
        convention=CONVENTION,
    ).dirty_price


def test_modified_duration_matches_independent_central_price_derivative():
    with localcontext() as context:
        context.prec = 40
        y, h = D("0.0875"), D("0.0001")
        base = _price(y)
        derivative = (_price(y + h) - _price(y - h)) / (D("2") * h)
        estimated = -derivative * (D("1") + y) / base
        analytic = calculate_bond_risk_measures(
            settlement_date=SETTLEMENT, cash_flows=FLOWS,
            annual_effective_yield=y, convention=CONVENTION,
        )
        assert abs(analytic.modified_duration - estimated) < D("1e-7")


def test_convexity_matches_independent_second_price_derivative():
    with localcontext() as context:
        context.prec = 40
        y, h = D("0.0875"), D("0.0001")
        base = _price(y)
        second_derivative = (_price(y + h) - D("2") * base + _price(y - h)) / (h * h)
        estimated = second_derivative / base
        analytic = calculate_bond_risk_measures(
            settlement_date=SETTLEMENT, cash_flows=FLOWS,
            annual_effective_yield=y, convention=CONVENTION,
        )
        assert abs(analytic.convexity - estimated) < D("1e-7")


def test_price_scale_is_linear_for_same_yield_and_schedule():
    base = _price(D("0.0875"))
    scaled_flows = tuple(BondCashFlow(f.payment_date, f.amount * D("1000")) for f in FLOWS)
    scaled = calculate_bond_price(
        settlement_date=SETTLEMENT, cash_flows=scaled_flows,
        annual_effective_yield=D("0.0875"), convention=CONVENTION,
    )
    assert scaled.dirty_price == base * D("1000")


def test_risk_measures_are_positive_for_positive_fixed_cash_flows():
    result = calculate_bond_risk_measures(
        settlement_date=SETTLEMENT, cash_flows=FLOWS,
        annual_effective_yield=D("0.0875"), convention=CONVENTION,
    )
    assert result.macaulay_duration > 0
    assert result.modified_duration > 0
    assert result.convexity > 0
    assert result.dv01 > 0
