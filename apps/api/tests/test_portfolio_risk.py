from decimal import Decimal

import pytest

from app.domains.quantitative_finance import (
    calculate_covariance_portfolio_risk,
    calculate_return_risk_statistics,
    covariance_matrix_from_values,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal


def test_return_statistics_match_hand_calculated_sample_risk() -> None:
    result = calculate_return_risk_statistics(
        (D("0.1"), D("0.2"), D("0.3")),
        downside_target=D("0.15"),
        periods_per_year=12,
    )
    # Mean=.2; sample variance=(.01+0+.01)/(3-1)=.01.
    assert result.arithmetic_mean_return == D("0.2")
    assert result.sample_variance == D("0.01")
    assert result.sample_standard_deviation == D("0.1")
    assert D("0.028") < result.downside_deviation < D("0.029")
    assert result.annualised_volatility is not None
    assert abs(result.annualised_volatility**2 - D("0.12")) < D("1e-48")
    assert result.maximum_drawdown == D("0")
    assert result.observation_count == 3
    assert result.returns == (D("0.1"), D("0.2"), D("0.3"))


def test_maximum_drawdown_uses_compounded_wealth_and_peak_to_trough_loss() -> None:
    result = calculate_return_risk_statistics(
        (D("0.1"), D("-0.2"), D("0.1"))
    )
    assert result.maximum_drawdown == D("-0.2")
    assert D("0.115") < result.downside_deviation < D("0.116")


def test_downside_deviation_uses_all_observations_and_zero_is_not_missing() -> None:
    result = calculate_return_risk_statistics(
        (D("-0.1"), D("0"), D("0.1")),
        downside_target=D("0"),
    )
    assert abs(result.downside_deviation**2 - D("0.01") / D("3")) < D("1e-27")


def test_return_risk_requires_two_finite_simple_returns() -> None:
    with pytest.raises(CalculationInputError, match="At least two"):
        calculate_return_risk_statistics((D("0.1"),))
    with pytest.raises(CalculationInputError, match="less than -1"):
        calculate_return_risk_statistics((D("0.1"), D("-1.1")))
    with pytest.raises(CalculationInputError, match="positive integer"):
        calculate_return_risk_statistics((D("0"), D("0.1")), periods_per_year=0)


def test_portfolio_variance_matches_independent_quadratic_form() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B"),
        ((D("0.04"), D("0.01")), (D("0.01"), D("0.09"))),
    )
    result = calculate_covariance_portfolio_risk(
        weights={"A": D("0.6"), "B": D("0.4")},
        expected_returns={"A": D("0.1"), "B": D("0.2")},
        covariance_matrix=covariance,
    )
    # Direct expansion: .6^2*.04 + 2*.6*.4*.01 + .4^2*.09 = .0336.
    assert result.expected_return == D("0.14")
    assert result.expected_asset_returns == (("A", D("0.1")), ("B", D("0.2")))
    assert result.covariance_matrix is covariance
    assert result.variance == D("0.0336")
    assert abs(result.standard_deviation**2 - D("0.0336")) < D("1e-48")


def test_component_risk_contributions_reconcile_to_portfolio_volatility() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B"),
        ((D("0.04"), D("0.01")), (D("0.01"), D("0.09"))),
    )
    result = calculate_covariance_portfolio_risk(
        weights={"A": D("0.6"), "B": D("0.4")},
        expected_returns={"A": D("0.1"), "B": D("0.2")},
        covariance_matrix=covariance,
    )
    components = dict(result.component_contributions)
    assert abs(sum(components.values(), D("0")) - result.standard_deviation) < D("1e-27")
    assert components["A"] > 0
    assert components["B"] > 0


def test_negative_component_contribution_is_preserved_for_a_hedge() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B"),
        ((D("0.04"), D("0.02")), (D("0.02"), D("0.09"))),
    )
    result = calculate_covariance_portfolio_risk(
        weights={"A": D("1.2"), "B": D("-0.2")},
        expected_returns={"A": D("0.1"), "B": D("0.05")},
        covariance_matrix=covariance,
    )
    assert dict(result.component_contributions)["B"] < 0


def test_zero_variance_portfolio_has_undefined_marginal_but_zero_components() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B"),
        ((D("1"), D("-1")), (D("-1"), D("1"))),
    )
    result = calculate_covariance_portfolio_risk(
        weights={"A": D("0.5"), "B": D("0.5")},
        expected_returns={"A": D("0.1"), "B": D("0.2")},
        covariance_matrix=covariance,
    )
    assert result.variance == D("0")
    assert result.standard_deviation == D("0")
    assert dict(result.marginal_contributions) == {"A": None, "B": None}
    assert dict(result.component_contributions) == {"A": D("0"), "B": D("0")}


def test_risk_rejects_non_psd_or_misaligned_inputs_without_repair() -> None:
    covariance = covariance_matrix_from_values(
        ("A", "B"),
        ((D("1"), D("2")), (D("2"), D("1"))),
    )
    with pytest.raises(CalculationInputError, match="not positive semidefinite"):
        calculate_covariance_portfolio_risk(
            weights={"A": D("0.5"), "B": D("0.5")},
            expected_returns={"A": D("0.1"), "B": D("0.2")},
            covariance_matrix=covariance,
        )

    valid = covariance_matrix_from_values(("A",), ((D("1"),),))
    with pytest.raises(CalculationInputError, match="sum to 1"):
        calculate_covariance_portfolio_risk(
            weights={"A": D("0.9")},
            expected_returns={"A": D("0.1")},
            covariance_matrix=valid,
        )
    with pytest.raises(CalculationInputError, match="asset IDs do not match"):
        calculate_covariance_portfolio_risk(
            weights={"B": D("1")},
            expected_returns={"A": D("0.1")},
            covariance_matrix=valid,
        )
