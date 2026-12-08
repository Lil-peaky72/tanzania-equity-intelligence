from datetime import date
from decimal import Decimal

import pytest

from app.domains.financial_statement_analysis import (
    BALANCE_SHEET,
    CASH_FLOW_STATEMENT,
    INCOME_STATEMENT,
    FinancialStatementPeriod,
)
from app.domains.quantitative_finance.cost_of_capital import (
    CAPMResult,
    WACCResult,
    CalculationInputError,
)
from app.domains.quantitative_finance.model_validation import (
    ValidationStatus,
    validate_capm_result,
    validate_financial_statement_period,
    validate_wacc_result,
)

D = Decimal


def test_capm_validation_passes_independently_reconciled_result() -> None:
    report = validate_capm_result(CAPMResult(D("0.12"), D("0.95"), D("0.0678"), D("0.18441")))
    assert report.status is ValidationStatus.PASSED
    assert report.checks_passed == 1
    assert report.checks_failed == 0


def test_capm_validation_flags_unusual_beta_without_rejecting_formula() -> None:
    report = validate_capm_result(CAPMResult(D("0.12"), D("-0.2"), D("0.06"), D("0.108")))
    assert report.status is ValidationStatus.WARNING
    assert any(issue.code == "capm.negative_beta" for issue in report.issues)


def test_wacc_validation_checks_weights_tax_shield_and_total() -> None:
    result = WACCResult(
        market_value_of_equity=D("600"),
        market_value_of_debt=D("400"),
        equity_weight=D("0.6"),
        debt_weight=D("0.4"),
        cost_of_equity=D("0.18"),
        pre_tax_cost_of_debt=D("0.10"),
        corporate_tax_rate=D("0.30"),
        after_tax_cost_of_debt=D("0.07"),
        wacc=D("0.136"),
    )
    report = validate_wacc_result(result)
    assert report.status is ValidationStatus.PASSED
    assert report.checks_passed == 4


def test_wacc_validation_detects_corrupted_calculated_output() -> None:
    result = WACCResult(
        market_value_of_equity=D("600"), market_value_of_debt=D("400"),
        equity_weight=D("0.5"), debt_weight=D("0.5"),
        cost_of_equity=D("0.18"), pre_tax_cost_of_debt=D("0.10"),
        corporate_tax_rate=D("0.30"), after_tax_cost_of_debt=D("0.07"),
        wacc=D("0.136"),
    )
    report = validate_wacc_result(result)
    assert report.status is ValidationStatus.FAILED
    assert report.checks_failed == 2


def make_period(year: int, *, assets="800", liabilities="500", equity="300",
                opening="100", change="25", closing="125", revenue="1000"):
    return FinancialStatementPeriod(
        period_start=date(year, 1, 1), period_end=date(year, 12, 31),
        duration_months=12, currency="TZS", source_reference=f"source-{year}",
        statements={
            INCOME_STATEMENT: {"revenue": D(revenue), "net_profit": D("120")},
            BALANCE_SHEET: {
                "total_assets": D(assets), "total_liabilities": D(liabilities),
                "total_equity": D(equity),
            },
            CASH_FLOW_STATEMENT: {
                "opening_cash": D(opening), "net_change_in_cash": D(change),
                "closing_cash": D(closing),
            },
        },
    )


def test_statement_validation_passes_balance_sheet_and_cash_reconciliation() -> None:
    report = validate_financial_statement_period(make_period(2025))
    assert report.status is ValidationStatus.PASSED
    assert report.checks_passed == 2


def test_statement_validation_fails_unbalanced_equation_and_cash_reconciliation() -> None:
    report = validate_financial_statement_period(
        make_period(2025, equity="290", closing="130")
    )
    assert report.status is ValidationStatus.FAILED
    assert report.checks_failed == 2


def test_statement_validation_warns_on_large_comparable_movement() -> None:
    report = validate_financial_statement_period(
        make_period(2025, revenue="1600"),
        prior_period=make_period(2024, revenue="1000"),
    )
    assert report.status is ValidationStatus.WARNING
    assert any(issue.code.endswith(".revenue") for issue in report.issues)


def test_statement_validation_suppresses_movement_checks_for_different_durations() -> None:
    prior = make_period(2024)
    current = FinancialStatementPeriod(
        period_start=date(2025, 1, 1), period_end=date(2025, 6, 30),
        duration_months=6, currency="TZS", source_reference="half-year",
        statements=prior.statements,
    )
    report = validate_financial_statement_period(current, prior_period=prior)
    assert report.status is ValidationStatus.WARNING
    assert any(issue.code == "statement.comparative_duration_mismatch" for issue in report.issues)


def test_validation_does_not_mutate_analyst_inputs() -> None:
    period = make_period(2025, revenue="1000")
    before = dict(period.statements[INCOME_STATEMENT])
    validate_financial_statement_period(period)
    assert dict(period.statements[INCOME_STATEMENT]) == before


def test_statement_validation_rejects_negative_thresholds() -> None:
    with pytest.raises(CalculationInputError, match="cannot be negative"):
        validate_financial_statement_period(make_period(2025), unusual_movement_threshold=D("-0.1"))


from app.domains.quantitative_finance.benchmark_performance import (
    BenchmarkPerformanceResult,
)
from app.domains.quantitative_finance.discounted_cash_flow import calculate_dcf
from app.domains.quantitative_finance.model_validation import (
    validate_benchmark_performance_result,
    validate_dcf_result,
)


def test_benchmark_performance_validation_reconciles_jensen_alpha() -> None:
    result = BenchmarkPerformanceResult(
        observation_count=24,
        risk_free_rate_per_period=D("0.01"),
        asset_arithmetic_mean=D("0.03"),
        benchmark_arithmetic_mean=D("0.02"),
        beta=D("1.2"),
        jensen_alpha_per_period=D("0.008"),
        sharpe_ratio_annualized=D("1.5"),
        sortino_ratio_annualized=D("2.0"),
        treynor_ratio_annualized=D("0.2"),
        tracking_error_annualized=D("0.1"),
        information_ratio_annualized=D("0.8"),
    )
    report = validate_benchmark_performance_result(result)
    assert report.status is ValidationStatus.PASSED


def test_benchmark_performance_validation_flags_corrupted_alpha_and_short_sample() -> None:
    result = BenchmarkPerformanceResult(
        observation_count=5, risk_free_rate_per_period=D("0.01"),
        asset_arithmetic_mean=D("0.03"), benchmark_arithmetic_mean=D("0.02"),
        beta=D("1.2"), jensen_alpha_per_period=D("0.5"),
        sharpe_ratio_annualized=None, sortino_ratio_annualized=None,
        treynor_ratio_annualized=D("0.2"), tracking_error_annualized=D("0.1"),
        information_ratio_annualized=D("0.8"),
    )
    report = validate_benchmark_performance_result(result)
    assert report.status is ValidationStatus.FAILED
    assert report.checks_warned == 2


def test_dcf_validation_reconciles_independent_valuation_bridge() -> None:
    result = calculate_dcf(
        forecast_free_cash_flows=(D("100"), D("120"), D("140")),
        wacc=D("0.10"), terminal_growth_rate=D("0.03"),
        net_debt=D("50"), diluted_shares=D("10"),
    )
    report = validate_dcf_result(result)
    assert report.status is ValidationStatus.PASSED
    assert report.checks_failed == 0


def test_dcf_validation_detects_corrupted_output_field() -> None:
    from dataclasses import replace
    result = calculate_dcf(
        forecast_free_cash_flows=(D("100"), D("120")),
        wacc=D("0.10"), terminal_growth_rate=D("0.03"),
        net_debt=D("0"), diluted_shares=D("10"),
    )
    report = validate_dcf_result(replace(result, value_per_share=result.value_per_share + D("1")))
    assert report.status is ValidationStatus.FAILED
    assert any(issue.code == "dcf.value_per_share" for issue in report.issues)



def test_wacc_validation_reports_invalid_tax_rate_without_arithmetic_failure() -> None:
    result = WACCResult(
        market_value_of_equity=D("600"), market_value_of_debt=D("400"),
        equity_weight=D("0.6"), debt_weight=D("0.4"),
        cost_of_equity=D("0.18"), pre_tax_cost_of_debt=D("0.10"),
        corporate_tax_rate=D("-0.05"), after_tax_cost_of_debt=D("0.105"),
        wacc=D("0.15"),
    )
    report = validate_wacc_result(result)
    assert report.status is ValidationStatus.FAILED
    assert report.checks_failed == 1
    assert report.issues[0].code == "wacc.tax_rate_range"


def test_dcf_validation_rejects_non_positive_wacc() -> None:
    from dataclasses import replace

    result = calculate_dcf(
        forecast_free_cash_flows=(D("100"), D("120")),
        wacc=D("0.10"), terminal_growth_rate=D("0.03"),
        net_debt=D("0"), diluted_shares=D("10"),
    )
    report = validate_dcf_result(replace(result, wacc=D("-0.01")))
    assert report.status is ValidationStatus.FAILED
    assert report.issues[0].code == "dcf.non_positive_wacc"


def test_dcf_validation_flags_invalid_forecast_period_number() -> None:
    from dataclasses import replace

    result = calculate_dcf(
        forecast_free_cash_flows=(D("100"), D("120")),
        wacc=D("0.10"), terminal_growth_rate=D("0.03"),
        net_debt=D("0"), diluted_shares=D("10"),
    )
    malformed_period = replace(result.periods[0], period=-1)
    report = validate_dcf_result(replace(result, periods=(malformed_period, result.periods[1])))
    assert report.status is ValidationStatus.FAILED
    assert any(issue.code == "dcf.invalid_period_number" for issue in report.issues)


def test_dcf_validation_rejects_non_finite_period_inputs() -> None:
    from dataclasses import replace

    result = calculate_dcf(
        forecast_free_cash_flows=(D("100"), D("120")),
        wacc=D("0.10"), terminal_growth_rate=D("0.03"),
        net_debt=D("0"), diluted_shares=D("10"),
    )
    malformed_period = replace(result.periods[0], free_cash_flow=D("NaN"))
    with pytest.raises(CalculationInputError, match="must be finite"):
        validate_dcf_result(replace(result, periods=(malformed_period, result.periods[1])))



def test_wacc_validation_rejects_negative_pre_tax_debt_cost() -> None:
    result = WACCResult(
        market_value_of_equity=D("600"), market_value_of_debt=D("400"),
        equity_weight=D("0.6"), debt_weight=D("0.4"),
        cost_of_equity=D("0.18"), pre_tax_cost_of_debt=D("-0.01"),
        corporate_tax_rate=D("0.30"), after_tax_cost_of_debt=D("-0.007"),
        wacc=D("0.1052"),
    )
    report = validate_wacc_result(result)
    assert report.status is ValidationStatus.FAILED
    assert report.issues[0].code == "wacc.negative_debt_cost"
