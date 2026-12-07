from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.portfolio_analytics import (
    annualize_risk_statistics,
    calculate_covariance_analysis,
    calculate_portfolio_risk,
    calculate_return_statistics,
)

D = Decimal


def test_return_statistics_match_independent_sample_calculation() -> None:
    result = calculate_return_statistics(
        (D("0.10"), D("-0.05"), D("0.15"), D("0.00"))
    )
    assert result.observation_count == 4
    assert result.arithmetic_mean == D("0.05")
    assert result.sample_variance == D("0.008333333333333333333333333333")
    assert result.maximum_drawdown == D("0.05")
    assert result.downside_deviation == D("0.025")


def test_return_statistics_compound_drawdown_from_running_peak() -> None:
    result = calculate_return_statistics(
        (D("0.10"), D("-0.20"), D("0.05"), D("-0.10"))
    )
    # Wealth: 1.10, 0.88, 0.924, 0.8316; peak remains 1.10.
    assert result.maximum_drawdown == D("0.244")


def test_return_statistics_reject_invalid_simple_returns_and_short_samples() -> None:
    with pytest.raises(CalculationInputError, match="at least 2"):
        calculate_return_statistics((D("0.01"),))
    with pytest.raises(CalculationInputError, match="less than -1"):
        calculate_return_statistics((D("0.01"), D("-1.01")))
    with pytest.raises(CalculationInputError, match="Decimal"):
        calculate_return_statistics((D("0.01"), 0.02))  # type: ignore[arg-type]


def test_covariance_and_correlation_match_independent_example() -> None:
    analysis = calculate_covariance_analysis(
        (
            (D("0.01"), D("0.02"), D("0.03")),
            (D("0.02"), D("0.04"), D("0.06")),
        )
    )
    assert analysis.observation_count == 3
    assert analysis.asset_means == (D("0.02"), D("0.04"))
    assert analysis.covariance_matrix[0][0] == D("0.0001")
    assert analysis.covariance_matrix[0][1] == D("0.0002")
    assert analysis.covariance_matrix[1][1] == D("0.0004")
    assert analysis.correlation_matrix[0][1] == D("1")


def test_covariance_rejects_unaligned_series_and_marks_zero_variance_correlation_undefined() -> None:
    with pytest.raises(CalculationInputError, match="equal"):
        calculate_covariance_analysis(
            ((D("0.01"), D("0.02")), (D("0.01"), D("0.02"), D("0.03")))
        )
    analysis = calculate_covariance_analysis(
        ((D("0.01"), D("0.01")), (D("0.02"), D("0.03")))
    )
    assert analysis.correlation_matrix[0][0] is None
    assert analysis.correlation_matrix[0][1] is None


def test_portfolio_risk_and_euler_contributions_reconcile() -> None:
    result = calculate_portfolio_risk(
        asset_returns=(
            (D("0.01"), D("0.02"), D("0.03")),
            (D("0.02"), D("0.04"), D("0.06")),
        ),
        weights=(D("0.5"), D("0.5")),
    )
    assert result.expected_period_return == D("0.03")
    assert result.portfolio_variance == D("0.000225")
    assert result.portfolio_standard_deviation == D("0.015")
    assert sum(result.component_risk_contributions, D("0")) == result.portfolio_standard_deviation
    assert sum(result.percentage_risk_contributions, D("0")) == D("1")


def test_portfolio_risk_supports_explicit_short_selling() -> None:
    returns = (
        (D("0.01"), D("0.02"), D("0.03")),
        (D("0.02"), D("0.04"), D("0.06")),
    )
    with pytest.raises(CalculationInputError, match="Negative weights"):
        calculate_portfolio_risk(
            asset_returns=returns, weights=(D("1.2"), D("-0.2"))
        )
    result = calculate_portfolio_risk(
        asset_returns=returns,
        weights=(D("1.2"), D("-0.2")),
        allow_short_selling=True,
    )
    assert result.asset_weights == (D("1.2"), D("-0.2"))


def test_portfolio_risk_rejects_invalid_weights_and_zero_risk() -> None:
    returns = (
        (D("0.01"), D("0.02"), D("0.03")),
        (D("0.02"), D("0.04"), D("0.06")),
    )
    with pytest.raises(CalculationInputError, match="sum exactly"):
        calculate_portfolio_risk(asset_returns=returns, weights=(D("0.4"), D("0.4")))
    with pytest.raises(CalculationInputError, match="positive"):
        calculate_portfolio_risk(
            asset_returns=returns,
            weights=(D("2"), D("-1")),
            allow_short_selling=True,
        )


def test_annualization_requires_explicit_period_frequency() -> None:
    result = annualize_risk_statistics(
        arithmetic_mean=D("0.01"),
        standard_deviation=D("0.02"),
        periods_per_year=252,
    )
    assert result.annualized_arithmetic_return == D("2.52")
    assert result.annualized_volatility == D("0.3174901573277508708601938904")


def test_annualization_rejects_invalid_inputs() -> None:
    with pytest.raises(CalculationInputError, match="positive"):
        annualize_risk_statistics(
            arithmetic_mean=D("0.01"),
            standard_deviation=D("0.02"),
            periods_per_year=0,
        )
    with pytest.raises(CalculationInputError, match="integer"):
        annualize_risk_statistics(
            arithmetic_mean=D("0.01"),
            standard_deviation=D("0.02"),
            periods_per_year=12.5,  # type: ignore[arg-type]
        )

def test_portfolio_risk_can_use_zero_variance_asset_without_fabricating_correlation() -> None:
    result = calculate_portfolio_risk(
        asset_returns=(
            (D("0.01"), D("0.01"), D("0.01")),
            (D("0.02"), D("0.04"), D("0.06")),
        ),
        weights=(D("0.5"), D("0.5")),
    )
    assert result.asset_expected_returns == (D("0.01"), D("0.04"))
    assert result.portfolio_variance == D("0.0001")
    assert result.covariance_matrix[0][0] == D("0")
