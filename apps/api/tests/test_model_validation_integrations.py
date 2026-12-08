from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from app.domains.quantitative_finance.model_validation import ValidationStatus
from app.domains.quantitative_finance.model_validation_integrations import (
    validate_bond_price_result,
    validate_bond_risk_measures_result,
    validate_credit_spread_risk_result,
    validate_portfolio_risk_result,
    validate_ytm_result,
)


D = Decimal


def test_portfolio_risk_validation_reconciles_weights_and_euler_contributions():
    result = SimpleNamespace(
        asset_weights=(D("0.6"), D("0.4")),
        asset_expected_returns=(D("0.08"), D("0.06")),
        expected_period_return=D("0.072"),
        portfolio_variance=D("0.04"),
        portfolio_standard_deviation=D("0.2"),
        component_risk_contributions=(D("0.12"), D("0.08")),
        covariance_matrix=((D("0.04"), D("0")), (D("0"), D("0.04"))),
    )
    report = validate_portfolio_risk_result(result)
    assert report.status is ValidationStatus.PASSED


def test_portfolio_risk_validation_flags_broken_euler_sum():
    result = SimpleNamespace(
        asset_weights=(D("0.6"), D("0.4")),
        asset_expected_returns=(D("0.08"), D("0.06")),
        expected_period_return=D("0.072"),
        portfolio_variance=D("0.04"),
        portfolio_standard_deviation=D("0.2"),
        component_risk_contributions=(D("0.12"), D("0.09")),
        covariance_matrix=((D("0.04"), D("0")), (D("0"), D("0.04"))),
    )
    report = validate_portfolio_risk_result(result)
    assert report.status is ValidationStatus.FAILED
    assert any(issue.code == "portfolio.euler_contributions" for issue in report.issues)

def test_bond_price_validation_reconciles_discounted_cash_flows():
    settlement = date(2026, 1, 1)
    flow = SimpleNamespace(
        payment_date=date(2027, 1, 1),
        amount=D("110"),
        year_fraction=D("1"),
        present_value=D("100"),
    )
    result = SimpleNamespace(
        settlement_date=settlement,
        annual_effective_yield=D("0.10"),
        dirty_price=D("100"),
        discounted_cash_flows=(flow,),
    )
    assert validate_bond_price_result(result).status is ValidationStatus.PASSED


def test_ytm_validation_flags_residual_mismatch():
    result = SimpleNamespace(
        dirty_price=D("100"),
        repriced_dirty_price=D("100.01"),
        price_residual=D("0"),
        annual_effective_yield=D("0.05"),
        iterations=12,
    )
    report = validate_ytm_result(result)
    assert report.status is ValidationStatus.FAILED


def test_bond_risk_measures_validate_modified_duration_identity():
    result = SimpleNamespace(
        annual_effective_yield=D("0.10"),
        dirty_price=D("100"),
        macaulay_duration=D("2.2"),
        modified_duration=D("2"),
        convexity=D("5"),
        dv01=D("0.02"),
    )
    assert validate_bond_risk_measures_result(result).status is ValidationStatus.PASSED


def test_credit_spread_validation_reconciles_scenario_arithmetic():
    scenario = SimpleNamespace(
        spread_change=D("0.01"),
        stressed_yield=D("0.06"),
        stressed_dirty_price=D("95"),
        price_change=D("-5"),
    )
    result = SimpleNamespace(
        reference_yield=D("0.03"),
        initial_credit_spread=D("0.02"),
        base_yield=D("0.05"),
        base_dirty_price=D("100"),
        cs01=D("0.01"),
        spread_duration=D("1"),
        scenarios=(scenario,),
    )
    assert validate_credit_spread_risk_result(result).status is ValidationStatus.PASSED
