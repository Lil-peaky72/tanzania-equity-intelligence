from datetime import date, datetime
from decimal import Decimal

import pytest

from app.domains.fixed_income import (
    BondCashFlow,
    DayCountConvention,
    calculate_bond_price,
    solve_yield_to_maturity,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal
CONVENTION = DayCountConvention.ACTUAL_365_FIXED
SETTLEMENT = date(2025, 1, 1)


def sample_flows():
    return (
        BondCashFlow(date(2025, 7, 2), D("5")),
        BondCashFlow(date(2026, 1, 1), D("105")),
    )


def test_price_is_sum_of_discounted_explicit_cash_flows():
    result = calculate_bond_price(
        settlement_date=SETTLEMENT,
        cash_flows=sample_flows(),
        annual_effective_yield=D("0.10"),
        convention=CONVENTION,
    )
    expected = D("5") / (D("1.10") ** (D(182) / D(365)))
    expected += D("105") / D("1.10")
    assert result.dirty_price == expected
    assert len(result.discounted_cash_flows) == 2


def test_price_and_ytm_round_trip():
    flows = sample_flows()
    original_yield = D("0.10")
    price = calculate_bond_price(
        settlement_date=SETTLEMENT,
        cash_flows=flows,
        annual_effective_yield=original_yield,
        convention=CONVENTION,
    ).dirty_price
    solved = solve_yield_to_maturity(
        settlement_date=SETTLEMENT,
        cash_flows=flows,
        dirty_price=price,
        convention=CONVENTION,
        price_tolerance=D("1e-18"),
    )
    assert abs(solved.annual_effective_yield - original_yield) < D("1e-16")
    assert abs(solved.price_residual) <= D("1e-18")


@pytest.mark.parametrize("yield_rate", [D("0"), D("-0.05"), D("0.25"), D("1.5")])
def test_ytm_solver_handles_zero_negative_and_positive_yields(yield_rate):
    flows = sample_flows()
    price = calculate_bond_price(
        settlement_date=SETTLEMENT,
        cash_flows=flows,
        annual_effective_yield=yield_rate,
        convention=CONVENTION,
    ).dirty_price
    solved = solve_yield_to_maturity(
        settlement_date=SETTLEMENT,
        cash_flows=flows,
        dirty_price=price,
        convention=CONVENTION,
        price_tolerance=D("1e-17"),
    )
    assert abs(solved.annual_effective_yield - yield_rate) < D("1e-15")


def test_price_decreases_as_yield_increases():
    low = calculate_bond_price(
        settlement_date=SETTLEMENT,
        cash_flows=sample_flows(),
        annual_effective_yield=D("0.05"),
        convention=CONVENTION,
    )
    high = calculate_bond_price(
        settlement_date=SETTLEMENT,
        cash_flows=sample_flows(),
        annual_effective_yield=D("0.15"),
        convention=CONVENTION,
    )
    assert low.dirty_price > high.dirty_price


@pytest.mark.parametrize(
    "flows",
    [
        (),
        (BondCashFlow(date(2024, 12, 31), D("100")),),
        (BondCashFlow(date(2025, 7, 1), D("0")),),
        (BondCashFlow(date(2025, 7, 1), D("-1")),),
        (
            BondCashFlow(date(2025, 8, 1), D("10")),
            BondCashFlow(date(2025, 7, 1), D("100")),
        ),
        (
            BondCashFlow(date(2025, 7, 1), D("10")),
            BondCashFlow(date(2025, 7, 1), D("100")),
        ),
        (BondCashFlow(datetime(2025, 7, 1), D("100")),),
    ],
)
def test_invalid_cash_flow_schedules_are_rejected(flows):
    with pytest.raises(CalculationInputError):
        calculate_bond_price(
            settlement_date=SETTLEMENT,
            cash_flows=flows,
            annual_effective_yield=D("0.10"),
            convention=CONVENTION,
        )


@pytest.mark.parametrize("yield_rate", [D("-1"), D("-1.1")])
def test_yield_at_or_below_minus_one_is_rejected(yield_rate):
    with pytest.raises(CalculationInputError, match="greater than -1"):
        calculate_bond_price(
            settlement_date=SETTLEMENT,
            cash_flows=sample_flows(),
            annual_effective_yield=yield_rate,
            convention=CONVENTION,
        )


@pytest.mark.parametrize("price", [D("0"), D("-10"), D("NaN")])
def test_ytm_rejects_non_positive_or_non_finite_dirty_price(price):
    with pytest.raises(CalculationInputError):
        solve_yield_to_maturity(
            settlement_date=SETTLEMENT,
            cash_flows=sample_flows(),
            dirty_price=price,
            convention=CONVENTION,
        )


def test_solver_rejects_non_positive_tolerance_and_invalid_iteration_count():
    kwargs = dict(
        settlement_date=SETTLEMENT,
        cash_flows=sample_flows(),
        dirty_price=D("100"),
        convention=CONVENTION,
    )
    with pytest.raises(CalculationInputError, match="tolerance"):
        solve_yield_to_maturity(**kwargs, price_tolerance=D("0"))
    with pytest.raises(CalculationInputError, match="max_iterations"):
        solve_yield_to_maturity(**kwargs, max_iterations=0)
