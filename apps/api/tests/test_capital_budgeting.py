from decimal import Decimal

import pytest

from app.domains.quantitative_finance.capital_budgeting import (
    calculate_discounted_payback_period,
    calculate_mirr,
    calculate_npv,
    calculate_payback_period,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal


def test_npv_includes_initial_investment_at_period_zero():
    result = calculate_npv((D("-100"), D("60"), D("60")), discount_rate=D("0.10"))
    assert result.net_present_value.quantize(D("0.000001")) == D("4.132231")
    assert result.cash_flows[0] == D("-100")


def test_npv_supports_negative_discount_rate_above_minus_one():
    result = calculate_npv((D("-100"), D("110")), discount_rate=D("0.10"))
    assert result.net_present_value == D("0")


def test_mirr_uses_separate_finance_and_reinvestment_rates():
    result = calculate_mirr(
        (D("-100"), D("60"), D("60")),
        finance_rate=D("0.10"),
        reinvestment_rate=D("0.10"),
    )
    assert result.present_value_of_negative_cash_flows == D("100")
    assert result.future_value_of_positive_cash_flows == D("126.00")
    assert result.modified_internal_rate_of_return.quantize(D("0.000001")) == D("0.122497")


def test_mirr_handles_interim_outflows_and_inflows():
    result = calculate_mirr(
        (D("-100"), D("150"), D("-20"), D("30")),
        finance_rate=D("0.08"),
        reinvestment_rate=D("0.12"),
    )
    assert result.present_value_of_negative_cash_flows > D("100")
    assert result.future_value_of_positive_cash_flows > D("180")


def test_simple_payback_interpolates_fractional_period():
    result = calculate_payback_period((D("-100"), D("40"), D("90")))
    assert result.recovered is True
    assert result.periods_to_recovery == D("1") + D("60") / D("90")


def test_simple_payback_returns_none_when_not_recovered():
    result = calculate_payback_period((D("-100"), D("30"), D("40")))
    assert result.recovered is False
    assert result.periods_to_recovery is None


def test_discounted_payback_uses_discounted_cash_flows():
    result = calculate_discounted_payback_period(
        (D("-100"), D("60"), D("60")), discount_rate=D("0.10")
    )
    assert result.discounted is True
    assert result.discount_rate == D("0.10")
    assert result.periods_to_recovery is not None
    assert result.periods_to_recovery > D("1")


@pytest.mark.parametrize(
    "cash_flows, rate",
    [
        ((D("-100"),), D("0.10")),
        ((D("-100"), D("NaN")), D("0.10")),
        ((D("-100"), D("100")), D("-1")),
        ((D("-100"), D("100")), D("Infinity")),
    ],
)
def test_npv_rejects_invalid_inputs(cash_flows, rate):
    with pytest.raises(CalculationInputError):
        calculate_npv(cash_flows, discount_rate=rate)


def test_mirr_requires_both_positive_and_negative_cash_flows():
    with pytest.raises(CalculationInputError, match="negative"):
        calculate_mirr(
            (D("10"), D("20")),
            finance_rate=D("0.1"),
            reinvestment_rate=D("0.1"),
        )
    with pytest.raises(CalculationInputError, match="positive"):
        calculate_mirr(
            (D("-10"), D("-20")),
            finance_rate=D("0.1"),
            reinvestment_rate=D("0.1"),
        )


def test_mirr_rejects_rate_at_or_below_minus_one():
    with pytest.raises(CalculationInputError, match="greater than -100"):
        calculate_mirr(
            (D("-100"), D("120")),
            finance_rate=D("-1"),
            reinvestment_rate=D("0.1"),
        )


def test_payback_supports_initially_recovered_project():
    result = calculate_payback_period((D("10"), D("-5")))
    assert result.periods_to_recovery == D("0")
