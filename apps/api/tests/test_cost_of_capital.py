from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import (
    CalculationInputError,
    calculate_capm,
    calculate_wacc,
)

D = Decimal


def test_capm_matches_independent_hand_calculation() -> None:
    result = calculate_capm(
        risk_free_rate=D("0.1175"),
        beta=D("0.95"),
        equity_risk_premium=D("0.0678"),
    )
    assert result.cost_of_equity == D("0.181910")
    assert result.method_version == "1.0.0"


def test_capm_preserves_negative_beta_without_clamping() -> None:
    result = calculate_capm(
        risk_free_rate=D("0.04"), beta=D("-0.5"), equity_risk_premium=D("0.06")
    )
    assert result.cost_of_equity == D("0.010")


def test_capm_rejects_binary_float_inputs() -> None:
    with pytest.raises(CalculationInputError, match="Decimal"):
        calculate_capm(
            risk_free_rate=0.1,  # type: ignore[arg-type]
            beta=D("1"),
            equity_risk_premium=D("0.05"),
        )


@pytest.mark.parametrize("bad_value", [D("NaN"), D("Infinity"), D("-Infinity")])
def test_capm_rejects_non_finite_inputs(bad_value: Decimal) -> None:
    with pytest.raises(CalculationInputError, match="finite"):
        calculate_capm(
            risk_free_rate=bad_value,
            beta=D("1"),
            equity_risk_premium=D("0.05"),
        )


def test_wacc_uses_market_value_weights_and_after_tax_debt_cost() -> None:
    result = calculate_wacc(
        market_value_of_equity=D("700"),
        market_value_of_debt=D("300"),
        cost_of_equity=D("0.18"),
        pre_tax_cost_of_debt=D("0.12"),
        corporate_tax_rate=D("0.30"),
    )
    assert result.equity_weight == D("0.7")
    assert result.debt_weight == D("0.3")
    assert result.after_tax_cost_of_debt == D("0.0840")
    assert result.wacc == D("0.15120")


def test_wacc_with_no_debt_equals_cost_of_equity() -> None:
    result = calculate_wacc(
        market_value_of_equity=D("100"),
        market_value_of_debt=D("0"),
        cost_of_equity=D("0.14"),
        pre_tax_cost_of_debt=D("0.10"),
        corporate_tax_rate=D("0.30"),
    )
    assert result.wacc == D("0.14")
    assert result.debt_weight == D("0")


def test_wacc_with_no_equity_equals_after_tax_cost_of_debt() -> None:
    result = calculate_wacc(
        market_value_of_equity=D("0"),
        market_value_of_debt=D("100"),
        cost_of_equity=D("0.14"),
        pre_tax_cost_of_debt=D("0.10"),
        corporate_tax_rate=D("0.30"),
    )
    assert result.wacc == D("0.070")
    assert result.equity_weight == D("0")


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"market_value_of_equity": D("-1")}, "cannot be negative"),
        ({"market_value_of_debt": D("-1")}, "cannot be negative"),
        ({"market_value_of_equity": D("0"), "market_value_of_debt": D("0")}, "must be positive"),
        ({"pre_tax_cost_of_debt": D("-0.01")}, "cannot be negative"),
        ({"corporate_tax_rate": D("-0.01")}, "between 0 and 1"),
        ({"corporate_tax_rate": D("1.01")}, "between 0 and 1"),
    ],
)
def test_wacc_rejects_invalid_inputs(overrides: dict[str, Decimal], message: str) -> None:
    values = {
        "market_value_of_equity": D("700"),
        "market_value_of_debt": D("300"),
        "cost_of_equity": D("0.18"),
        "pre_tax_cost_of_debt": D("0.12"),
        "corporate_tax_rate": D("0.30"),
    }
    values.update(overrides)
    with pytest.raises(CalculationInputError, match=message):
        calculate_wacc(**values)


def test_wacc_weights_sum_to_one() -> None:
    result = calculate_wacc(
        market_value_of_equity=D("125"),
        market_value_of_debt=D("375"),
        cost_of_equity=D("0.16"),
        pre_tax_cost_of_debt=D("0.09"),
        corporate_tax_rate=D("0.25"),
    )
    assert result.equity_weight + result.debt_weight == D("1")
