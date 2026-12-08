from decimal import Decimal, localcontext
from fractions import Fraction

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.discounted_cash_flow import calculate_dcf

D = Decimal


def test_dcf_calculates_explicit_cash_flows_terminal_value_and_equity_bridge() -> None:
    result = calculate_dcf(
        forecast_free_cash_flows=(D("100"), D("110"), D("120")),
        wacc=D("0.10"), terminal_growth_rate=D("0.03"),
        net_debt=D("200"), diluted_shares=D("50"),
        other_claims=D("10"), non_operating_assets=D("25"),
    )
    assert result.present_value_of_forecast_cash_flows.quantize(D("0.000001")) == D("271.975958")
    assert result.next_year_free_cash_flow == D("123.60")
    assert result.terminal_value.quantize(D("0.000001")) == D("1765.714286")
    assert result.enterprise_value.quantize(D("0.000001")) == D("1598.583235")
    assert result.equity_value.quantize(D("0.000001")) == D("1413.583235")
    assert result.value_per_share.quantize(D("0.000001")) == D("28.271665")
    assert len(result.periods) == 3


def test_dcf_supports_negative_interim_fcf_and_net_cash() -> None:
    result = calculate_dcf(
        forecast_free_cash_flows=(D("-20"), D("40")), wacc=D("0.12"),
        terminal_growth_rate=D("0.02"), net_debt=D("-15"), diluted_shares=D("10"),
    )
    assert result.periods[0].free_cash_flow == D("-20")
    assert result.equity_value == result.enterprise_value + D("15")


def test_dcf_requires_positive_terminal_year_fcf() -> None:
    with pytest.raises(CalculationInputError, match="Terminal-year"):
        calculate_dcf(
            forecast_free_cash_flows=(D("100"), D("0")), wacc=D("0.10"),
            terminal_growth_rate=D("0.02"), net_debt=D("0"), diluted_shares=D("10"),
        )


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"forecast_free_cash_flows": ()}, "At least one"),
        ({"wacc": D("0")}, "greater than zero"),
        ({"wacc": D("0.03"), "terminal_growth_rate": D("0.03")}, "greater than terminal"),
        ({"wacc": D("0.02"), "terminal_growth_rate": D("0.03")}, "greater than terminal"),
        ({"terminal_growth_rate": D("-1")}, "greater than -100%"),
        ({"diluted_shares": D("0")}, "greater than zero"),
        ({"diluted_shares": D("-1")}, "greater than zero"),
    ],
)
def test_dcf_rejects_invalid_assumptions(overrides: dict, message: str) -> None:
    values = {
        "forecast_free_cash_flows": (D("100"), D("110")),
        "wacc": D("0.10"), "terminal_growth_rate": D("0.02"),
        "net_debt": D("0"), "diluted_shares": D("10"),
    }
    values.update(overrides)
    with pytest.raises(CalculationInputError, match=message):
        calculate_dcf(**values)


def test_dcf_rejects_non_finite_cash_flow() -> None:
    with pytest.raises(CalculationInputError, match="finite"):
        calculate_dcf(
            forecast_free_cash_flows=(D("100"), D("NaN")), wacc=D("0.10"),
            terminal_growth_rate=D("0.02"), net_debt=D("0"), diluted_shares=D("10"),
        )


def test_dcf_zero_net_debt_claims_and_assets_bridge_correctly() -> None:
    result = calculate_dcf(
        forecast_free_cash_flows=(D("100"),), wacc=D("0.10"),
        terminal_growth_rate=D("0.02"), net_debt=D("0"),
        diluted_shares=D("10"), other_claims=D("5"), non_operating_assets=D("12"),
    )
    assert result.equity_value == result.enterprise_value - D("5") + D("12")


def test_dcf_matches_independent_exact_fraction_oracle() -> None:
    """Cross-check the Decimal engine against rational arithmetic.

    Fraction calculations are deliberately independent of the production
    discount-factor and terminal-value implementation.
    """
    cash_flows = (100, 110, 120)
    wacc = Fraction(10, 100)
    growth = Fraction(3, 100)
    pv_forecast = sum(
        (Fraction(amount, 1) / (1 + wacc) ** period)
        for period, amount in enumerate(cash_flows, start=1)
    )
    next_year_fcf = Fraction(cash_flows[-1], 1) * (1 + growth)
    terminal_value = next_year_fcf / (wacc - growth)
    pv_terminal = terminal_value / (1 + wacc) ** len(cash_flows)
    enterprise_value = pv_forecast + pv_terminal
    equity_value = enterprise_value - 200 - 10 + 25
    value_per_share = equity_value / 50

    def as_decimal(value: Fraction) -> Decimal:
        return Decimal(value.numerator) / Decimal(value.denominator)

    result = calculate_dcf(
        forecast_free_cash_flows=tuple(D(str(value)) for value in cash_flows),
        wacc=D("0.10"),
        terminal_growth_rate=D("0.03"),
        net_debt=D("200"),
        diluted_shares=D("50"),
        other_claims=D("10"),
        non_operating_assets=D("25"),
    )

    with localcontext() as context:
        context.prec = 45
        tolerance = D("1e-24")
        assert abs(result.present_value_of_forecast_cash_flows - as_decimal(pv_forecast)) < tolerance
        assert abs(result.next_year_free_cash_flow - as_decimal(next_year_fcf)) < tolerance
        assert abs(result.terminal_value - as_decimal(terminal_value)) < tolerance
        assert abs(result.terminal_value_present_value - as_decimal(pv_terminal)) < tolerance
        assert abs(result.enterprise_value - as_decimal(enterprise_value)) < tolerance
        assert abs(result.equity_value - as_decimal(equity_value)) < tolerance
        assert abs(result.value_per_share - as_decimal(value_per_share)) < tolerance
