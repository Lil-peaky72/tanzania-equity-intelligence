from datetime import date
from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.money_weighted_returns import (
    DatedCashFlow,
    calculate_money_weighted_return,
)

D = Decimal


def test_single_investment_and_terminal_value_produce_expected_annualized_xirr():
    result = calculate_money_weighted_return([
        DatedCashFlow(date(2025, 1, 1), D("-100")),
        DatedCashFlow(date(2026, 1, 1), D("110")),
    ])
    assert abs(result.annualized_xirr - D("0.10")) < D("1e-25")
    assert abs(result.since_inception_return - D("0.10")) < D("1e-25")
    assert result.elapsed_days == 365


def test_intermediate_contribution_is_weighted_by_its_actual_date():
    result = calculate_money_weighted_return([
        DatedCashFlow(date(2025, 1, 1), D("-100")),
        DatedCashFlow(date(2025, 7, 1), D("-100")),
        DatedCashFlow(date(2026, 1, 1), D("220")),
    ])
    assert result.annualized_xirr > D("0.10")
    assert result.annualized_xirr < D("0.30")


def test_since_inception_return_is_deannualized_for_less_than_one_year():
    result = calculate_money_weighted_return([
        DatedCashFlow(date(2026, 9, 1), D("-1000000")),
        DatedCashFlow(date(2026, 9, 10), D("-75000")),
        DatedCashFlow(date(2026, 9, 30), D("1100000")),
    ])
    assert result.elapsed_days == 29
    assert result.annualized_xirr > D("0.30")
    assert result.since_inception_return > D("0.02")
    assert result.since_inception_return < D("0.03")


def test_same_day_cash_flows_are_aggregated_before_root_selection():
    result = calculate_money_weighted_return([
        DatedCashFlow(date(2025, 1, 1), D("-60")),
        DatedCashFlow(date(2025, 1, 1), D("-40")),
        DatedCashFlow(date(2026, 1, 1), D("110")),
    ])
    assert abs(result.annualized_xirr - D("0.10")) < D("1e-25")
    assert result.cash_flow_count == 2


@pytest.mark.parametrize("flows, message", [
    ([], "At least two dated"),
    ([DatedCashFlow(date(2025, 1, 1), D("-100"))], "At least two dated"),
    ([DatedCashFlow(date(2025, 1, 1), D("100")), DatedCashFlow(date(2026, 1, 1), D("-110"))], "first net cash flow"),
    ([DatedCashFlow(date(2025, 1, 1), D("-100")), DatedCashFlow(date(2026, 1, 1), D("-110"))], "final net cash flow"),
    ([DatedCashFlow(date(2025, 1, 1), D("-100")), DatedCashFlow(date(2025, 6, 1), D("20")), DatedCashFlow(date(2026, 1, 1), D("-30")), DatedCashFlow(date(2026, 2, 1), D("150"))], "exactly one sign transition"),
    ([DatedCashFlow(date(2025, 1, 1), D("-100")), DatedCashFlow(date(2025, 1, 1), D("100"))], "two non-zero dated"),
])
def test_rejects_unsupported_or_invalid_cash_flow_series(flows, message):
    with pytest.raises(CalculationInputError, match=message):
        calculate_money_weighted_return(flows)


def test_rejects_non_finite_cash_flows():
    with pytest.raises(CalculationInputError, match="finite"):
        calculate_money_weighted_return([
            DatedCashFlow(date(2025, 1, 1), D("-100")),
            DatedCashFlow(date(2026, 1, 1), D("Infinity")),
        ])
