from decimal import Decimal

import pytest

from app.domains.quantitative_finance import (
    StressScenarioType,
    calculate_portfolio_stress,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal


def test_hypothetical_stress_reconciles_asset_impacts_to_portfolio_value() -> None:
    result = calculate_portfolio_stress(
        scenario_id="market-down-20",
        scenario_name="Broad market decline",
        scenario_type=StressScenarioType.HYPOTHETICAL,
        portfolio_value=D("1000000"),
        weights={"TBL": D("0.6"), "NMB": D("0.4")},
        asset_shocks={"TBL": D("-0.20"), "NMB": D("-0.10")},
        assumption_notes="Illustrative shocks supplied by the analyst.",
    )
    impacts = {item.asset_id: item.profit_loss for item in result.asset_impacts}
    assert impacts == {"TBL": D("-120000.000"), "NMB": D("-40000.000")}
    assert result.total_profit_loss == D("-160000.000")
    assert result.stressed_portfolio_value == D("840000.000")
    assert result.portfolio_return == D("-0.16")
    assert sum(impacts.values(), D("0")) == result.total_profit_loss


def test_historical_scenario_requires_evidence_reference() -> None:
    with pytest.raises(CalculationInputError, match="source_reference"):
        calculate_portfolio_stress(
            scenario_id="historical-event",
            scenario_name="Observed market event",
            scenario_type=StressScenarioType.HISTORICAL,
            portfolio_value=D("100"),
            weights={"A": D("1")},
            asset_shocks={"A": D("-0.1")},
        )


def test_historical_scenario_preserves_source_reference() -> None:
    result = calculate_portfolio_stress(
        scenario_id="historical-event",
        scenario_name="Observed market event",
        scenario_type=StressScenarioType.HISTORICAL,
        portfolio_value=D("100"),
        weights={"A": D("1")},
        asset_shocks={"A": D("-0.1")},
        source_reference="Official source, table 4, retrieved 2026-12-07",
    )
    assert result.source_reference.startswith("Official source")


def test_hypothetical_scenario_requires_assumption_notes() -> None:
    with pytest.raises(CalculationInputError, match="assumption_notes"):
        calculate_portfolio_stress(
            scenario_id="hypothetical",
            scenario_name="Hypothetical",
            scenario_type=StressScenarioType.HYPOTHETICAL,
            portfolio_value=D("100"),
            weights={"A": D("1")},
            asset_shocks={"A": D("-0.1")},
        )


def test_missing_or_extra_asset_shocks_are_rejected() -> None:
    with pytest.raises(CalculationInputError, match="asset IDs do not match"):
        calculate_portfolio_stress(
            scenario_id="mismatch",
            scenario_name="Mismatch",
            scenario_type=StressScenarioType.HYPOTHETICAL,
            portfolio_value=D("100"),
            weights={"A": D("0.5"), "B": D("0.5")},
            asset_shocks={"A": D("-0.1")},
            assumption_notes="Test",
        )


def test_weights_must_sum_to_one_and_negative_weights_are_supported() -> None:
    with pytest.raises(CalculationInputError, match="sum to 1"):
        calculate_portfolio_stress(
            scenario_id="bad-weights",
            scenario_name="Bad weights",
            scenario_type=StressScenarioType.HYPOTHETICAL,
            portfolio_value=D("100"),
            weights={"A": D("0.8"), "B": D("0.1")},
            asset_shocks={"A": D("-0.1"), "B": D("0.1")},
            assumption_notes="Test",
        )

    result = calculate_portfolio_stress(
        scenario_id="hedged",
        scenario_name="Hedged portfolio",
        scenario_type=StressScenarioType.HYPOTHETICAL,
        portfolio_value=D("100"),
        weights={"A": D("1.2"), "B": D("-0.2")},
        asset_shocks={"A": D("-0.1"), "B": D("0.2")},
        assumption_notes="Illustrative hedged exposure.",
    )
    assert result.total_profit_loss == D("-16.0")
    assert result.portfolio_return == D("-0.16")
    assert result.asset_impacts[1].profit_loss == D("-4.00")


def test_asset_simple_return_shock_cannot_be_below_total_loss() -> None:
    with pytest.raises(CalculationInputError, match="less than -1"):
        calculate_portfolio_stress(
            scenario_id="invalid-shock",
            scenario_name="Invalid shock",
            scenario_type=StressScenarioType.HYPOTHETICAL,
            portfolio_value=D("100"),
            weights={"A": D("1")},
            asset_shocks={"A": D("-1.01")},
            assumption_notes="Test",
        )


def test_portfolio_value_must_be_positive_and_decimal() -> None:
    base = {
        "scenario_id": "test",
        "scenario_name": "Test",
        "scenario_type": StressScenarioType.HYPOTHETICAL,
        "weights": {"A": D("1")},
        "asset_shocks": {"A": D("0")},
        "assumption_notes": "Test",
    }
    with pytest.raises(CalculationInputError, match="greater than zero"):
        calculate_portfolio_stress(portfolio_value=D("0"), **base)
    with pytest.raises(CalculationInputError, match="must be supplied as Decimal"):
        calculate_portfolio_stress(portfolio_value=100, **base)
