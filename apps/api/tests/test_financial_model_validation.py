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
