"""Unified, non-mutating validation for TEI financial models and statements.

Validation distinguishes mathematical failure from analyst-review warnings.
It never repairs, imputes, rounds, or changes analyst-supplied values.
Rates and returns use decimal fractions (0.12 means 12%).
"""
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Mapping

from app.domains.financial_statement_analysis import (
    BALANCE_SHEET,
    CASH_FLOW_STATEMENT,
    FinancialStatementPeriod,
    analyze_financial_statements,
)
from app.domains.quantitative_finance.cost_of_capital import (
    CAPMResult,
    WACCResult,
    CalculationInputError,
    _finite_decimal,
)

RULESET_VERSION = "financial-model-validation-v1"
_ZERO = Decimal("0")
_ONE = Decimal("1")


class ValidationStatus(StrEnum):
    PASSED = "passed"
    WARNING = "warning"
    FAILED = "failed"


class ValidationSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    code: str
    severity: ValidationSeverity
    message: str
    affected_inputs: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ModelValidationReport:
    model_name: str
    status: ValidationStatus
    ruleset_version: str
    checks_passed: int
    checks_warned: int
    checks_failed: int
    issues: tuple[ValidationIssue, ...]

    @property
    def is_valid(self) -> bool:
        return self.status is not ValidationStatus.FAILED


def _report(model_name: str, issues: list[ValidationIssue]) -> ModelValidationReport:
    failed = sum(issue.severity is ValidationSeverity.ERROR for issue in issues)
    warned = sum(issue.severity is ValidationSeverity.WARNING for issue in issues)
    passed = sum(issue.severity is ValidationSeverity.INFO for issue in issues)
    status = (
        ValidationStatus.FAILED if failed
        else ValidationStatus.WARNING if warned
        else ValidationStatus.PASSED
    )
    return ModelValidationReport(
        model_name=model_name,
        status=status,
        ruleset_version=RULESET_VERSION,
        checks_passed=passed,
        checks_warned=warned,
        checks_failed=failed,
        issues=tuple(issues),
    )


def validate_capm_result(result: CAPMResult) -> ModelValidationReport:
    """Check CAPM arithmetic and flag unusual but mathematically possible inputs."""
    if not isinstance(result, CAPMResult):
        raise CalculationInputError("result must be a CAPMResult.")
    rf = _finite_decimal("risk_free_rate", result.risk_free_rate)
    beta = _finite_decimal("beta", result.beta)
    erp = _finite_decimal("equity_risk_premium", result.equity_risk_premium)
    ke = _finite_decimal("cost_of_equity", result.cost_of_equity)
    issues: list[ValidationIssue] = []

    expected = rf + beta * erp
    if ke != expected:
        issues.append(ValidationIssue(
            "capm.formula_mismatch", ValidationSeverity.ERROR,
            "Reported cost of equity does not reconcile to Rf + beta × ERP.",
            ("risk_free_rate", "beta", "equity_risk_premium", "cost_of_equity"),
        ))
    else:
        issues.append(ValidationIssue(
            "capm.formula_reconciled", ValidationSeverity.INFO,
            "Cost of equity reconciles to the CAPM equation.",
            ("risk_free_rate", "beta", "equity_risk_premium", "cost_of_equity"),
        ))
    if beta < _ZERO:
        issues.append(ValidationIssue(
            "capm.negative_beta", ValidationSeverity.WARNING,
            "Negative beta is mathematically valid but should be reviewed against the estimation sample.",
            ("beta",),
        ))
    if rf < _ZERO or rf > _ONE:
        issues.append(ValidationIssue(
            "capm.unusual_risk_free_rate", ValidationSeverity.WARNING,
            "Risk-free rate is outside the broad 0%–100% review range; confirm units and period.",
            ("risk_free_rate",),
        ))
    if abs(erp) > _ONE:
        issues.append(ValidationIssue(
            "capm.unusual_equity_risk_premium", ValidationSeverity.WARNING,
            "Absolute equity risk premium exceeds 100%; confirm units and market-risk basis.",
            ("equity_risk_premium",),
        ))
    return _report("CAPM", issues)


def validate_wacc_result(result: WACCResult) -> ModelValidationReport:
    """Reconcile market-value weights, tax shield and WACC arithmetic."""
    if not isinstance(result, WACCResult):
        raise CalculationInputError("result must be a WACCResult.")
    issues: list[ValidationIssue] = []
    equity = _finite_decimal("market_value_of_equity", result.market_value_of_equity)
    debt = _finite_decimal("market_value_of_debt", result.market_value_of_debt)
    total = equity + debt
    if total <= _ZERO:
        raise CalculationInputError("WACC validation requires positive total capital.")
    expected_ew = equity / total
    expected_dw = debt / total
    expected_kd = result.pre_tax_cost_of_debt * (_ONE - result.corporate_tax_rate)
    expected_wacc = expected_ew * result.cost_of_equity + expected_dw * expected_kd

    checks = (
        ("wacc.equity_weight", result.equity_weight, expected_ew, "Equity weight does not reconcile to market-value capital structure."),
        ("wacc.debt_weight", result.debt_weight, expected_dw, "Debt weight does not reconcile to market-value capital structure."),
        ("wacc.after_tax_debt", result.after_tax_cost_of_debt, expected_kd, "After-tax cost of debt does not reconcile to Kd × (1 − tax rate)."),
        ("wacc.total", result.wacc, expected_wacc, "WACC does not reconcile to the weighted cost of equity and after-tax debt."),
    )
    for code, actual, expected, message in checks:
        _finite_decimal(code, actual)
        issues.append(ValidationIssue(
            code,
            ValidationSeverity.INFO if actual == expected else ValidationSeverity.ERROR,
            message if actual != expected else message.replace("does not reconcile", "reconciles"),
            ("market_value_of_equity", "market_value_of_debt", "cost_of_equity", "pre_tax_cost_of_debt", "corporate_tax_rate"),
        ))
    if result.corporate_tax_rate < _ZERO or result.corporate_tax_rate > _ONE:
        issues.append(ValidationIssue(
            "wacc.tax_rate_range", ValidationSeverity.ERROR,
            "Corporate tax rate must be between 0 and 1.",
            ("corporate_tax_rate",),
        ))
    return _report("WACC", issues)


def validate_financial_statement_period(
    period: FinancialStatementPeriod,
    *,
    prior_period: FinancialStatementPeriod | None = None,
    balance_tolerance: Decimal = _ZERO,
    unusual_movement_threshold: Decimal = Decimal("0.50"),
) -> ModelValidationReport:
    """Validate explicit statement reconciliations and comparative movements.

    Cash reconciliation is performed only when all three named cash-flow
    concepts are present: opening_cash, net_change_in_cash, closing_cash.
    Movement warnings use absolute percentage change from the prior value;
    they are review flags, not accounting errors.
    """
    if not isinstance(period, FinancialStatementPeriod):
        raise CalculationInputError("period must be a FinancialStatementPeriod.")
    tolerance = _finite_decimal("balance_tolerance", balance_tolerance)
    threshold = _finite_decimal("unusual_movement_threshold", unusual_movement_threshold)
    if tolerance < _ZERO or threshold < _ZERO:
        raise CalculationInputError("Validation tolerances and thresholds cannot be negative.")
    issues: list[ValidationIssue] = []

    analysis = analyze_financial_statements(period)
    equation = analysis.accounting_equation
    if equation is None:
        issues.append(ValidationIssue(
            "statement.balance_sheet_totals_missing", ValidationSeverity.WARNING,
            "Accounting equation was not checked because total assets, total liabilities or total equity is missing.",
            ("total_assets", "total_liabilities", "total_equity"),
        ))
    elif abs(equation.difference) > tolerance:
        issues.append(ValidationIssue(
            "statement.accounting_equation_unbalanced", ValidationSeverity.ERROR,
            f"Assets differ from liabilities plus equity by {equation.difference} {period.currency}.",
            ("total_assets", "total_liabilities", "total_equity"),
        ))
    else:
        issues.append(ValidationIssue(
            "statement.accounting_equation_balanced", ValidationSeverity.INFO,
            "Assets reconcile to liabilities plus equity within the configured tolerance.",
            ("total_assets", "total_liabilities", "total_equity"),
        ))

    cash_items = period.statements.get(CASH_FLOW_STATEMENT, {})
    cash_keys = ("opening_cash", "net_change_in_cash", "closing_cash")
    if any(key in cash_items for key in cash_keys):
        if not all(cash_items.get(key) is not None for key in cash_keys):
            issues.append(ValidationIssue(
                "statement.cash_reconciliation_inputs_missing", ValidationSeverity.WARNING,
                "Cash reconciliation was not performed because one or more of opening_cash, net_change_in_cash and closing_cash are missing.",
                cash_keys,
            ))
        else:
            opening, change, closing = (cash_items[key] for key in cash_keys)
            difference = opening + change - closing
            if abs(difference) > tolerance:
                issues.append(ValidationIssue(
                    "statement.cash_reconciliation_failed", ValidationSeverity.ERROR,
                    f"Opening cash plus net change differs from closing cash by {difference} {period.currency}.",
                    cash_keys,
                ))
            else:
                issues.append(ValidationIssue(
                    "statement.cash_reconciliation_passed", ValidationSeverity.INFO,
                    "Opening cash plus net change reconciles to closing cash.",
                    cash_keys,
                ))

    if prior_period is not None:
        if not isinstance(prior_period, FinancialStatementPeriod):
            raise CalculationInputError("prior_period must be a FinancialStatementPeriod.")
        if prior_period.period_end >= period.period_end:
            raise CalculationInputError("prior_period must end before the current period.")
        if prior_period.currency != period.currency:
            raise CalculationInputError("Comparative periods must use the same currency.")
        if prior_period.duration_months != period.duration_months:
            issues.append(ValidationIssue(
                "statement.comparative_duration_mismatch", ValidationSeverity.WARNING,
                "Comparative periods have different durations; year-on-year movement flags are suppressed.",
                ("prior_period.duration_months", "period.duration_months"),
            ))
        else:
            for statement_type, current_items in period.statements.items():
                previous_items = prior_period.statements.get(statement_type, {})
                for name in sorted(set(current_items) & set(previous_items)):
                    old, new = previous_items[name], current_items[name]
                    if old is None or new is None or old == _ZERO:
                        continue
                    movement = abs(new - old) / abs(old)
                    if movement >= threshold and movement > _ZERO:
                        issues.append(ValidationIssue(
                            f"statement.unusual_movement.{statement_type}.{name}",
                            ValidationSeverity.WARNING,
                            f"{name} changed by {movement:.1%} versus the comparable prior period; review the source and business explanation.",
                            (f"prior.{statement_type}.{name}", f"current.{statement_type}.{name}"),
                        ))
    return _report("Financial statements", issues)
