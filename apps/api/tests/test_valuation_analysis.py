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

D = Decimal


def test_gordon_ddm_sensitivity_matches_direct_calculations() -> None:
    result = calculate_gordon_growth_ddm_sensitivity(
        next_dividend_per_share=D("100"),
        cost_of_equity_values=(D("0.10"), D("0.12"), D("0.14")),
        growth_rates=(D("0.02"), D("0.04")),
    )
    assert len(result.values_per_share) == 2
    assert all(len(row) == 3 for row in result.values_per_share)
    for row_index, growth in enumerate(result.growth_rates):
        for column_index, ke in enumerate(result.cost_of_equity_values):
            expected = calculate_gordon_growth_ddm(
                next_dividend_per_share=D("100"),
                cost_of_equity=ke,
                perpetual_growth_rate=growth,
            )
            assert result.values_per_share[row_index][column_index] == expected.value_per_share


def test_multistage_ddm_sensitivity_matches_direct_calculations() -> None:
    dividends = (D("50"), D("60"), D("72"))
    result = calculate_multistage_ddm_sensitivity(
        forecast_dividends_per_share=dividends,
        cost_of_equity_values=(D("0.10"), D("0.12")),
        growth_rates=(D("0.02"), D("0.03")),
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
        next_dividend_per_share=D("100"),
        cost_of_equity_values=(D("0.12"), D("0.14")),
        growth_rates=(D("0.02"), D("0.04")),
    )
    assert result.values_per_share[0][0] > result.values_per_share[0][1]
    assert result.values_per_share[0][0] < result.values_per_share[1][0]


def test_ddm_sensitivity_rejects_invalid_ke_growth_pair() -> None:
    with pytest.raises(CalculationInputError, match="greater than"):
        calculate_gordon_growth_ddm_sensitivity(
            next_dividend_per_share=D("100"),
            cost_of_equity_values=(D("0.03"),),
            growth_rates=(D("0.04"),),
        )


def test_ddm_scenarios_support_gordon_and_multistage_models() -> None:
    scenarios = (
        GordonDDMScenario(
            name="Gordon",
            next_dividend_per_share=D("100"),
            cost_of_equity=D("0.12"),
            perpetual_growth_rate=D("0.04"),
        ),
        MultistageDDMScenario(
            name="Multi-stage",
            forecast_dividends_per_share=(D("50"), D("60"), D("72")),
            cost_of_equity=D("0.12"),
            terminal_growth_rate=D("0.04"),
        ),
    )
    results = calculate_ddm_scenarios(scenarios)
    assert tuple(item.name for item in results) == ("Gordon", "Multi-stage")
    assert results[0].valuation == calculate_gordon_growth_ddm(
        next_dividend_per_share=D("100"),
        cost_of_equity=D("0.12"),
        perpetual_growth_rate=D("0.04"),
    )
    assert results[1].valuation == calculate_multistage_ddm(
        forecast_dividends_per_share=(D("50"), D("60"), D("72")),
        cost_of_equity=D("0.12"),
        terminal_growth_rate=D("0.04"),
    )


def test_ddm_scenarios_reject_duplicate_names_across_model_types() -> None:
    scenarios = (
        GordonDDMScenario("Base", D("100"), D("0.12"), D("0.03")),
        MultistageDDMScenario(" base ", (D("50"), D("60")), D("0.12"), D("0.03")),
    )
    with pytest.raises(CalculationInputError, match="unique"):
        calculate_ddm_scenarios(scenarios)


def test_ddm_scenarios_require_at_least_one_scenario() -> None:
    with pytest.raises(CalculationInputError, match="At least one"):
        calculate_ddm_scenarios(())
