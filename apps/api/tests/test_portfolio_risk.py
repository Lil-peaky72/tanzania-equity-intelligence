from decimal import Decimal

import pytest

from app.domains.quantitative_finance import (
    annualize_risk_statistics,
    calculate_portfolio_risk_from_covariance,
    calculate_return_statistics,
    covariance_matrix_from_values,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal


def test_existing_return_statistics_are_reused_with_sample_estimators() -> None:
    result = calculate_return_statistics(
        (D("0.1"), D("0.2"), D("0.3")),
        target_return=D("0.15"),
    )
    # Mean=.2; sample variance=(.01+0+.01)/(3-1)=.01.
    assert result.arithmetic_mean == D("0.2")
    assert result.sample_variance == D("0.01")
    assert result.sample_standard_deviation == D("0.1")
    assert D("0.028") < result.downside_deviation < D("0.029")
    assert result.maximum_drawdown == D("0")
    assert result.observation_count == 3


def test_maximum_drawdown_uses_compounded_wealth_and_existing_positive_loss_sign() -> None:
    result = calculate_return_statistics((D("0.1"), D("-0.2"), D("0.1")))
    assert result.maximum_drawdown == D("0.2")


def test_existing_annualisation_reports_arithmetic_return_and_volatility() -> None:
    risk = calculate_return_statistics(
        (D("0.1"), D("0.2"), D("0.3")),
        target_return=D("0.15"),
    )
    annualised = annualize_risk_statistics(
        arithmetic_mean=risk.arithmetic_mean,
        standard_deviation=risk.sample_standard_deviation,
        periods_per_year=12,
    )
    assert annualised.periods_per_year == 12
    assert annualised.annualized_arithmetic_return == D("2.4")
    assert abs(annualised.annualized_volatility**2 - D("0.12")) < D("1e-27")


def test_portfolio_variance_matches_independent_quadratic_form() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B"),
        ((D("0.04"), D("0.01")), (D("0.01"), D("0.09"))),
    )
    result = calculate_portfolio_risk_from_covariance(
        weights=(D("0.6"), D("0.4")),
        expected_returns=(D("0.1"), D("0.2")),
        covariance_matrix=covariance,
    )
    # Direct expansion: .6^2*.04 + 2*.6*.4*.01 + .4^2*.09 = .0336.
    assert result.expected_period_return == D("0.14")
    assert result.asset_weights == (D("0.6"), D("0.4"))
    assert result.asset_expected_returns == (D("0.1"), D("0.2"))
    assert result.covariance_matrix == covariance.values
    assert result.portfolio_variance == D("0.0336")


def test_component_risk_contributions_reconcile_to_portfolio_volatility() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B"),
        ((D("0.04"), D("0.01")), (D("0.01"), D("0.09"))),
    )
    result = calculate_portfolio_risk_from_covariance(
        weights=(D("0.6"), D("0.4")),
        expected_returns=(D("0.1"), D("0.2")),
        covariance_matrix=covariance,
    )
    assert abs(
        sum(result.component_risk_contributions, D("0"))
        - result.portfolio_standard_deviation
    ) < D("1e-27")
    assert result.component_risk_contributions[0] > 0
    assert result.component_risk_contributions[1] > 0


def test_short_positions_require_explicit_permission_and_keep_hedge_contribution() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B"),
        ((D("0.04"), D("0.02")), (D("0.02"), D("0.09"))),
    )
    with pytest.raises(CalculationInputError, match="Negative weights"):
        calculate_portfolio_risk_from_covariance(
            weights=(D("1.2"), D("-0.2")),
            expected_returns=(D("0.1"), D("0.05")),
            covariance_matrix=covariance,
        )

    result = calculate_portfolio_risk_from_covariance(
        weights=(D("1.2"), D("-0.2")),
        expected_returns=(D("0.1"), D("0.05")),
        covariance_matrix=covariance,
        allow_short_selling=True,
    )
    assert result.component_risk_contributions[1] < 0


def test_zero_risk_and_non_psd_covariance_are_not_silently_modified() -> None:
    zero_risk = covariance_matrix_from_values(
        ("A", "B"),
        ((D("1"), D("-1")), (D("-1"), D("1"))),
    )
    with pytest.raises(CalculationInputError, match="must be finite and positive"):
        calculate_portfolio_risk_from_covariance(
            weights=(D("0.5"), D("0.5")),
            expected_returns=(D("0.1"), D("0.2")),
            covariance_matrix=zero_risk,
        )

    non_psd = covariance_matrix_from_values(
        ("A", "B"),
        ((D("1"), D("2")), (D("2"), D("1"))),
    )
    with pytest.raises(CalculationInputError, match="not positive semidefinite"):
        calculate_portfolio_risk_from_covariance(
            weights=(D("0.5"), D("0.5")),
            expected_returns=(D("0.1"), D("0.2")),
            covariance_matrix=non_psd,
        )


def test_covariance_risk_rejects_bad_weights_and_asset_counts() -> None:
    covariance = covariance_matrix_from_values(("A", "B"), ((D("1"), D("0")), (D("0"), D("1"))))
    with pytest.raises(CalculationInputError, match="sum exactly"):
        calculate_portfolio_risk_from_covariance(
            weights=(D("0.4"), D("0.4")),
            expected_returns=(D("0.1"), D("0.2")),
            covariance_matrix=covariance,
        )
    with pytest.raises(CalculationInputError, match="One expected return"):
        calculate_portfolio_risk_from_covariance(
            weights=(D("0.5"), D("0.5")),
            expected_returns=(D("0.1"),),
            covariance_matrix=covariance,
        )
