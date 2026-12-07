from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.dividend_discount import (
    calculate_gordon_growth_ddm,
    calculate_multistage_ddm,
)

D = Decimal


def test_gordon_growth_ddm_uses_next_year_dividend() -> None:
    result = calculate_gordon_growth_ddm(
        next_dividend_per_share=D("100"),
        cost_of_equity=D("0.12"),
        perpetual_growth_rate=D("0.04"),
    )
    assert result.model == "gordon_growth"
    assert result.value_per_share == D("1250")
    assert result.terminal_value_present_value == D("1250")
    assert result.periods == ()


def test_multistage_ddm_discounts_explicit_dividends_and_terminal_value() -> None:
    result = calculate_multistage_ddm(
        forecast_dividends_per_share=(D("50"), D("60"), D("72")),
        cost_of_equity=D("0.12"),
        terminal_growth_rate=D("0.04"),
    )
    expected_explicit = (
        D("50") / D("1.12")
        + D("60") / (D("1.12") ** 2)
        + D("72") / (D("1.12") ** 3)
    )
    terminal_value = D("72") * D("1.04") / D("0.08")
    expected_terminal_pv = terminal_value / (D("1.12") ** 3)
    assert result.present_value_of_explicit_dividends == expected_explicit
    assert result.terminal_value == terminal_value
    assert abs(result.terminal_value_present_value - expected_terminal_pv) < D("0.000000000000000000000001")
    assert abs(result.value_per_share - (expected_explicit + expected_terminal_pv)) < D("0.000000000000000000000001")
    assert len(result.periods) == 3


def test_multistage_ddm_allows_zero_interim_dividend() -> None:
    result = calculate_multistage_ddm(
        forecast_dividends_per_share=(D("0"), D("20")),
        cost_of_equity=D("0.10"),
        terminal_growth_rate=D("0.02"),
    )
    assert result.periods[0].present_value == D("0")
    assert result.value_per_share > 0


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"cost_of_equity": D("0")}, "greater than zero"),
        ({"cost_of_equity": D("0.03"), "perpetual_growth_rate": D("0.03")}, "greater than"),
        ({"cost_of_equity": D("0.02"), "perpetual_growth_rate": D("0.03")}, "greater than"),
        ({"perpetual_growth_rate": D("-1")}, "greater than -100%"),
        ({"next_dividend_per_share": D("-1")}, "cannot be negative"),
        ({"next_dividend_per_share": D("NaN")}, "finite"),
    ],
)
def test_gordon_growth_ddm_rejects_invalid_inputs(overrides: dict, message: str) -> None:
    values = {
        "next_dividend_per_share": D("10"),
        "cost_of_equity": D("0.10"),
        "perpetual_growth_rate": D("0.02"),
    }
    values.update(overrides)
    with pytest.raises(CalculationInputError, match=message):
        calculate_gordon_growth_ddm(**values)


@pytest.mark.parametrize(
    "dividends, message",
    [
        ((), "At least one"),
        ((D("10"), D("-1")), "cannot be negative"),
        ((D("10"), D("0")), "Final explicit dividend"),
        ((D("10"), D("NaN")), "finite"),
    ],
)
def test_multistage_ddm_rejects_invalid_dividend_schedules(
    dividends: tuple[Decimal, ...], message: str
) -> None:
    with pytest.raises(CalculationInputError, match=message):
        calculate_multistage_ddm(
            forecast_dividends_per_share=dividends,
            cost_of_equity=D("0.10"),
            terminal_growth_rate=D("0.02"),
        )
