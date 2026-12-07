from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.discounted_cash_flow import calculate_dcf
from app.domains.quantitative_finance.valuation_analysis import (
    DCFScenario,
    calculate_dcf_scenarios,
    calculate_dcf_sensitivity,
)

D = Decimal


def test_dcf_sensitivity_grid_matches_independent_base_calculations() -> None:
    cash_flows = (D("100"), D("120"), D("140"))
    result = calculate_dcf_sensitivity(
        forecast_free_cash_flows=cash_flows,
        wacc_values=(D("0.09"), D("0.10"), D("0.11")),
        terminal_growth_rates=(D("0.02"), D("0.03")),
        net_debt=D("50"),
        diluted_shares=D("10"),
    )
    assert result.wacc_values == (D("0.09"), D("0.10"), D("0.11"))
    assert result.terminal_growth_rates == (D("0.02"), D("0.03"))
    assert len(result.values_per_share) == 2
    assert all(len(row) == 3 for row in result.values_per_share)
    for row_index, growth in enumerate(result.terminal_growth_rates):
        for column_index, wacc in enumerate(result.wacc_values):
            expected = calculate_dcf(
                forecast_free_cash_flows=cash_flows,
                wacc=wacc,
                terminal_growth_rate=growth,
                net_debt=D("50"),
                diluted_shares=D("10"),
            )
            assert result.values_per_share[row_index][column_index] == expected.value_per_share


def test_dcf_sensitivity_preserves_axis_order_and_value_direction() -> None:
    result = calculate_dcf_sensitivity(
        forecast_free_cash_flows=(D("100"), D("110")),
        wacc_values=(D("0.12"), D("0.10")),
        terminal_growth_rates=(D("0.02"), D("0.04")),
        net_debt=D("0"),
        diluted_shares=D("10"),
    )
    assert result.wacc_values == (D("0.12"), D("0.10"))
    assert result.terminal_growth_rates == (D("0.02"), D("0.04"))
    assert result.values_per_share[0][0] < result.values_per_share[0][1]
    assert result.values_per_share[0][0] < result.values_per_share[1][0]


@pytest.mark.parametrize(
    "wacc_values, growth_values, message",
    [
        ((), (D("0.02"),), "wacc_values"),
        ((D("0.10"),), (), "terminal_growth_rates"),
        ((D("0.10"), D("0.10")), (D("0.02"),), "duplicate"),
        ((D("0.10"),), (D("0.02"), D("0.02")), "duplicate"),
    ],
)
def test_dcf_sensitivity_rejects_invalid_axes(
    wacc_values: tuple[Decimal, ...],
    growth_values: tuple[Decimal, ...],
    message: str,
) -> None:
    with pytest.raises(CalculationInputError, match=message):
        calculate_dcf_sensitivity(
            forecast_free_cash_flows=(D("100"), D("110")),
            wacc_values=wacc_values,
            terminal_growth_rates=growth_values,
            net_debt=D("0"),
            diluted_shares=D("10"),
        )


def test_dcf_sensitivity_does_not_hide_invalid_wacc_growth_pair() -> None:
    with pytest.raises(CalculationInputError, match="greater than terminal"):
        calculate_dcf_sensitivity(
            forecast_free_cash_flows=(D("100"), D("110")),
            wacc_values=(D("0.10"), D("0.03")),
            terminal_growth_rates=(D("0.04"),),
            net_debt=D("0"),
            diluted_shares=D("10"),
        )


def test_dcf_scenarios_evaluate_explicit_assumptions_in_order() -> None:
    scenarios = (
        DCFScenario("Bear", (D("80"), D("90"), D("95")), D("0.12"), D("0.02"), D("60"), D("10")),
        DCFScenario("Base", (D("100"), D("110"), D("120")), D("0.10"), D("0.03"), D("50"), D("10")),
        DCFScenario("Bull", (D("120"), D("135"), D("150")), D("0.09"), D("0.04"), D("40"), D("10")),
    )
    results = calculate_dcf_scenarios(scenarios)
    assert tuple(item.name for item in results) == ("Bear", "Base", "Bull")
    assert results[0].valuation.value_per_share < results[1].valuation.value_per_share
    assert results[1].valuation.value_per_share < results[2].valuation.value_per_share
    assert results[1].valuation == calculate_dcf(
        forecast_free_cash_flows=scenarios[1].forecast_free_cash_flows,
        wacc=scenarios[1].wacc,
        terminal_growth_rate=scenarios[1].terminal_growth_rate,
        net_debt=scenarios[1].net_debt,
        diluted_shares=scenarios[1].diluted_shares,
    )


@pytest.mark.parametrize(
    "scenarios, message",
    [
        ((), "At least one"),
        (
            (
                DCFScenario("Base", (D("100"),), D("0.10"), D("0.02"), D("0"), D("10")),
                DCFScenario(" base ", (D("100"),), D("0.10"), D("0.02"), D("0"), D("10")),
            ),
            "unique",
        ),
        ((DCFScenario("  ", (D("100"),), D("0.10"), D("0.02"), D("0"), D("10")),), "non-empty"),
    ],
)
def test_dcf_scenarios_reject_invalid_scenario_collections(
    scenarios: tuple[DCFScenario, ...], message: str
) -> None:
    with pytest.raises(CalculationInputError, match=message):
        calculate_dcf_scenarios(scenarios)


from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.dividend_discount import (
    calculate_gordon_growth_ddm,
    calculate_multistage_ddm,
)
from app.domains.quantitative_finance.valuation_analysis import (
    GordonDDMScenario,
    MultistageDDMScenario,
    calculate_ddm_scenarios,
    calculate_gordon_growth_ddm_sensitivity,
    calculate_multistage_ddm_sensitivity,
)


def test_gordon_ddm_sensitivity_matches_direct_calculations() -> None:
    result = calculate_gordon_growth_ddm_sensitivity(
        next_dividend_per_share=Decimal("100"),
        cost_of_equity_values=(Decimal("0.10"), Decimal("0.12"), Decimal("0.14")),
        growth_rates=(Decimal("0.02"), Decimal("0.04")),
    )
    assert len(result.values_per_share) == 2
    assert all(len(row) == 3 for row in result.values_per_share)
    for row_index, growth in enumerate(result.growth_rates):
        for column_index, ke in enumerate(result.cost_of_equity_values):
            expected = calculate_gordon_growth_ddm(
                next_dividend_per_share=Decimal("100"),
                cost_of_equity=ke,
                perpetual_growth_rate=growth,
            )
            assert result.values_per_share[row_index][column_index] == expected.value_per_share


def test_multistage_ddm_sensitivity_matches_direct_calculations() -> None:
    dividends = (Decimal("50"), Decimal("60"), Decimal("72"))
    result = calculate_multistage_ddm_sensitivity(
        forecast_dividends_per_share=dividends,
        cost_of_equity_values=(Decimal("0.10"), Decimal("0.12")),
        growth_rates=(Decimal("0.02"), Decimal("0.03")),
    )
    for row_index, growth in enumerate(result.growth_rates):
        for column_index, ke in enumerate(result.cost_of_equity_values):
            expected = calculate_multistage_ddm(
                forecast_dividends_per_share=dividends,
                cost_of_equity=ke,
                terminal_growth_rate=growth,
            )
            assert result.values_per_share[row_index][column_index] == expected.value_per_share


def test_ddm_sensitivity_value_increases_with_growth_and_decreases_with_ke() -> None:
    result = calculate_gordon_growth_ddm_sensitivity(
        next_dividend_per_share=Decimal("100"),
        cost_of_equity_values=(Decimal("0.12"), Decimal("0.14")),
        growth_rates=(Decimal("0.02"), Decimal("0.04")),
    )
    assert result.values_per_share[0][0] > result.values_per_share[0][1]
    assert result.values_per_share[0][0] < result.values_per_share[1][0]


def test_ddm_sensitivity_rejects_invalid_ke_growth_pair() -> None:
    with pytest.raises(CalculationInputError, match="greater than"):
        calculate_gordon_growth_ddm_sensitivity(
            next_dividend_per_share=Decimal("100"),
            cost_of_equity_values=(Decimal("0.03"),),
            growth_rates=(Decimal("0.04"),),
        )


def test_ddm_scenarios_support_gordon_and_multistage_models() -> None:
    scenarios = (
        GordonDDMScenario("Gordon", Decimal("100"), Decimal("0.12"), Decimal("0.04")),
        MultistageDDMScenario(
            "Multi-stage",
            (Decimal("50"), Decimal("60"), Decimal("72")),
            Decimal("0.12"),
            Decimal("0.04"),
        ),
    )
    results = calculate_ddm_scenarios(scenarios)
    assert tuple(item.name for item in results) == ("Gordon", "Multi-stage")
    assert results[0].valuation == calculate_gordon_growth_ddm(
        next_dividend_per_share=Decimal("100"),
        cost_of_equity=Decimal("0.12"),
        perpetual_growth_rate=Decimal("0.04"),
    )
    assert results[1].valuation == calculate_multistage_ddm(
        forecast_dividends_per_share=(Decimal("50"), Decimal("60"), Decimal("72")),
        cost_of_equity=Decimal("0.12"),
        terminal_growth_rate=Decimal("0.04"),
    )


def test_ddm_scenarios_reject_duplicate_names_across_model_types() -> None:
    scenarios = (
        GordonDDMScenario("Base", Decimal("100"), Decimal("0.12"), Decimal("0.03")),
        MultistageDDMScenario(
            " base ", (Decimal("50"), Decimal("60")), Decimal("0.12"), Decimal("0.03")
        ),
    )
    with pytest.raises(CalculationInputError, match="unique"):
        calculate_ddm_scenarios(scenarios)


def test_ddm_scenarios_require_at_least_one_scenario() -> None:
    with pytest.raises(CalculationInputError, match="At least one"):
        calculate_ddm_scenarios(())
