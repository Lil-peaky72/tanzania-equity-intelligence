from datetime import date
from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.time_weighted_returns import (
    TimeWeightedPeriod,
    calculate_time_weighted_return,
)

D = Decimal


def test_no_external_flows_matches_simple_period_returns():
    result = calculate_time_weighted_return([
        TimeWeightedPeriod(date(2026, 1, 31), D("100"), D("110")),
        TimeWeightedPeriod(date(2026, 2, 28), D("110"), D("121")),
    ])
    assert result.period_returns == (D("0.1"), D("0.1"))
    assert result.cumulative_return == D("0.21")
    assert result.observation_count == 2


def test_beginning_inflow_is_neutralized_from_period_return():
    result = calculate_time_weighted_return([
        TimeWeightedPeriod(date(2026, 1, 31), D("100"), D("220"), D("100")),
    ])
    assert result.period_returns == (D("0.1"),)


def test_end_of_period_outflow_is_neutralized_from_period_return():
    result = calculate_time_weighted_return([
        TimeWeightedPeriod(date(2026, 1, 31), D("100"), D("90"), D("0"), D("20")),
    ])
    assert result.period_returns == (D("0.1"),)


def test_compounds_cash_flow_adjusted_period_returns_geometrically():
    result = calculate_time_weighted_return([
        TimeWeightedPeriod(date(2026, 1, 31), D("100"), D("110")),
        TimeWeightedPeriod(date(2026, 2, 28), D("110"), D("242"), D("110")),
    ])
    assert result.period_returns == (D("0.1"), D("0.1"))
    assert result.cumulative_return == D("0.21")


@pytest.mark.parametrize("period, message", [
    (TimeWeightedPeriod(date(2026, 1, 31), D("0"), D("10")), "positive beginning value"),
    (TimeWeightedPeriod(date(2026, 1, 31), D("10"), D("10"), D("-1")), "cannot be negative"),
    (TimeWeightedPeriod(date(2026, 1, 31), D("10"), D("10"), D("0"), D("-1")), "cannot be negative"),
    (TimeWeightedPeriod(date(2026, 1, 31), D("10"), D("NaN")), "finite"),
])
def test_rejects_invalid_period_values(period, message):
    with pytest.raises(CalculationInputError, match=message):
        calculate_time_weighted_return([period])


def test_requires_strictly_increasing_period_end_dates():
    period = TimeWeightedPeriod(date(2026, 1, 31), D("10"), D("11"))
    with pytest.raises(CalculationInputError, match="strictly increasing"):
        calculate_time_weighted_return([period, period])


def test_rejects_empty_or_wrong_input():
    with pytest.raises(CalculationInputError, match="At least one"):
        calculate_time_weighted_return([])
    with pytest.raises(CalculationInputError, match="TimeWeightedPeriod"):
        calculate_time_weighted_return(["not a period"])


def test_zero_value_after_total_loss_is_a_minus_one_return():
    result = calculate_time_weighted_return([
        TimeWeightedPeriod(date(2026, 1, 31), D("100"), D("0"))
    ])
    assert result.cumulative_return == D("-1")
