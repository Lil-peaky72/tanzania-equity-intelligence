"""Unified, non-mutating validation for TEI financial models and statements.

Validation distinguishes mathematical failure from analyst-review warnings.
It never repairs, imputes, rounds, or changes analyst-supplied values.
Rates and returns use decimal fractions (0.12 means 12%).
"""
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from app.domains.financial_statement_analysis import (
    BALANCE_SHEET,
    CASH_FLOW_STATEMENT,
    FinancialStatementPeriod,
    analyze_financial_statements,
)
from app.domains.quantitative_finance.benchmark_performance import BenchmarkPerformanceResult
from app.domains.quantitative_finance.discounted_cash_flow import DCFResult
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
    numeric_inputs = {
        "market_value_of_equity": result.market_value_of_equity,
        "market_value_of_debt": result.market_value_of_debt,
        "equity_weight": result.equity_weight,
        "debt_weight": result.debt_weight,
        "cost_of_equity": result.cost_of_equity,
        "pre_tax_cost_of_debt": result.pre_tax_cost_of_debt,
        "corporate_tax_rate": result.corporate_tax_rate,
        "after_tax_cost_of_debt": result.after_tax_cost_of_debt,
        "wacc": result.wacc,
    }
    for name, value in numeric_inputs.items():
        _finite_decimal(name, value)

    equity = result.market_value_of_equity
    debt = result.market_value_of_debt
    if result.corporate_tax_rate < _ZERO or result.corporate_tax_rate > _ONE:
        return _report("WACC", [ValidationIssue(
            "wacc.tax_rate_range", ValidationSeverity.ERROR,
            "Corporate tax rate must be between 0 and 1.",
            ("corporate_tax_rate",),
        )])
    if equity < _ZERO or debt < _ZERO:
        return _report("WACC", [ValidationIssue(
            "wacc.negative_capital_value", ValidationSeverity.ERROR,
            "Market values of equity and debt cannot be negative.",
            ("market_value_of_equity", "market_value_of_debt"),
        )])
    if result.pre_tax_cost_of_debt < _ZERO:
        return _report("WACC", [ValidationIssue(
            "wacc.negative_debt_cost", ValidationSeverity.ERROR,
            "Pre-tax cost of debt cannot be negative.",
            ("pre_tax_cost_of_debt",),
        )])
    total = equity + debt
    if total <= _ZERO:
        return _report("WACC", [ValidationIssue(
            "wacc.zero_capital", ValidationSeverity.ERROR,
            "WACC validation requires positive total market-value capital.",
            ("market_value_of_equity", "market_value_of_debt"),
        )])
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


def validate_benchmark_performance_result(
    result: BenchmarkPerformanceResult,
) -> ModelValidationReport:
    """Validate CAPM attribution and the structural integrity of risk metrics."""
    if not isinstance(result, BenchmarkPerformanceResult):
        raise CalculationInputError("result must be a BenchmarkPerformanceResult.")
    if isinstance(result.observation_count, bool) or not isinstance(result.observation_count, int) or result.observation_count < 2:
        raise CalculationInputError("Benchmark performance requires an integer observation count of at least 2.")
    issues: list[ValidationIssue] = []
    numeric_fields = {
        "risk_free_rate_per_period": result.risk_free_rate_per_period,
        "asset_arithmetic_mean": result.asset_arithmetic_mean,
        "benchmark_arithmetic_mean": result.benchmark_arithmetic_mean,
        "beta": result.beta,
        "jensen_alpha_per_period": result.jensen_alpha_per_period,
        "tracking_error_annualized": result.tracking_error_annualized,
    }
    for name, value in numeric_fields.items():
        _finite_decimal(name, value)
    expected_alpha = (
        result.asset_arithmetic_mean
        - (
            result.risk_free_rate_per_period
            + result.beta
            * (result.benchmark_arithmetic_mean - result.risk_free_rate_per_period)
        )
    )
    issues.append(ValidationIssue(
        "performance.jensen_alpha",
        ValidationSeverity.INFO if result.jensen_alpha_per_period == expected_alpha else ValidationSeverity.ERROR,
        "Jensen's alpha reconciles to mean asset return minus CAPM expected return."
        if result.jensen_alpha_per_period == expected_alpha
        else "Jensen's alpha does not reconcile to the supplied means, risk-free rate and beta.",
        ("asset_arithmetic_mean", "benchmark_arithmetic_mean", "risk_free_rate_per_period", "beta", "jensen_alpha_per_period"),
    ))
    if result.tracking_error_annualized < _ZERO:
        issues.append(ValidationIssue(
            "performance.negative_tracking_error", ValidationSeverity.ERROR,
            "Tracking error cannot be negative.", ("tracking_error_annualized",),
        ))
    else:
        issues.append(ValidationIssue(
            "performance.tracking_error_nonnegative", ValidationSeverity.INFO,
            "Tracking error is non-negative.", ("tracking_error_annualized",),
        ))
    optional_ratios = {
        "sharpe_ratio_annualized": result.sharpe_ratio_annualized,
        "sortino_ratio_annualized": result.sortino_ratio_annualized,
        "treynor_ratio_annualized": result.treynor_ratio_annualized,
        "information_ratio_annualized": result.information_ratio_annualized,
    }
    for name, value in optional_ratios.items():
        if value is not None:
            _finite_decimal(name, value)
    undefined = tuple(name for name, value in optional_ratios.items() if value is None)
    if undefined:
        issues.append(ValidationIssue(
            "performance.undefined_ratios", ValidationSeverity.WARNING,
            "One or more ratios are undefined because a denominator is zero: " + ", ".join(undefined) + ".",
            undefined,
        ))
    if result.observation_count < 12:
        issues.append(ValidationIssue(
            "performance.short_sample", ValidationSeverity.WARNING,
            "Fewer than 12 observations are available; estimates may be unstable.",
            ("observation_count",),
        ))
    else:
        issues.append(ValidationIssue(
            "performance.sample_size", ValidationSeverity.INFO,
            "At least 12 aligned observations are available; this does not guarantee statistical reliability.",
            ("observation_count",),
        ))
    return _report("Benchmark performance", issues)


def validate_dcf_result(result: DCFResult) -> ModelValidationReport:
    """Reconcile discounted cash flows, terminal value and equity bridge."""
    if not isinstance(result, DCFResult):
        raise CalculationInputError("result must be a DCFResult.")
    if not result.periods:
        raise CalculationInputError("DCF result must contain explicit forecast periods.")
    for name in ("wacc", "terminal_growth_rate", "net_debt", "other_claims", "non_operating_assets", "diluted_shares", "next_year_free_cash_flow", "terminal_value", "terminal_value_present_value", "present_value_of_forecast_cash_flows", "enterprise_value", "equity_value", "value_per_share"):
        _finite_decimal(name, getattr(result, name))
    if result.wacc <= _ZERO:
        return _report("Discounted cash flow", [ValidationIssue(
            "dcf.non_positive_wacc", ValidationSeverity.ERROR,
            "WACC must be greater than zero for this DCF methodology.",
            ("wacc",),
        )])
    if result.terminal_growth_rate <= Decimal("-1"):
        return _report("Discounted cash flow", [ValidationIssue(
            "dcf.invalid_terminal_growth", ValidationSeverity.ERROR,
            "Terminal growth must be greater than -100%.",
            ("terminal_growth_rate",),
        )])
    if result.wacc <= result.terminal_growth_rate:
        return _report("Discounted cash flow", [ValidationIssue(
            "dcf.terminal_growth_condition", ValidationSeverity.ERROR,
            "WACC must exceed terminal growth for a finite Gordon-growth terminal value.",
            ("wacc", "terminal_growth_rate"),
        )])
    if result.diluted_shares <= _ZERO:
        return _report("Discounted cash flow", [ValidationIssue(
            "dcf.diluted_shares", ValidationSeverity.ERROR,
            "Diluted shares must be positive to calculate value per share.",
            ("diluted_shares",),
        )])
    issues: list[ValidationIssue] = []
    expected_forecast_pv = _ZERO
    for index, period in enumerate(result.periods, start=1):
        if isinstance(period.period, bool) or not isinstance(period.period, int) or period.period < 1:
            issues.append(ValidationIssue(
                "dcf.invalid_period_number", ValidationSeverity.ERROR,
                "Each DCF forecast period must be a positive integer.",
                ("periods",),
            ))
            continue
        _finite_decimal(f"periods[{index}].free_cash_flow", period.free_cash_flow)
        _finite_decimal(f"periods[{index}].discount_factor", period.discount_factor)
        _finite_decimal(f"periods[{index}].present_value", period.present_value)
        if period.period != index:
            issues.append(ValidationIssue(
                "dcf.period_sequence", ValidationSeverity.ERROR,
                "DCF forecast periods must be sequential and begin at period 1.",
                ("periods",),
            ))
        expected_factor = _ONE / ((_ONE + result.wacc) ** period.period)
        if period.discount_factor != expected_factor:
            issues.append(ValidationIssue(
                f"dcf.discount_factor.{period.period}", ValidationSeverity.ERROR,
                "Forecast discount factor does not reconcile to the WACC and period.",
                ("wacc", "periods"),
            ))
        else:
            issues.append(ValidationIssue(
                f"dcf.discount_factor.{period.period}", ValidationSeverity.INFO,
                "Forecast discount factor reconciles.",
                ("wacc", "periods"),
            ))
        expected_pv = period.free_cash_flow * expected_factor
        if period.present_value != expected_pv:
            issues.append(ValidationIssue(
                f"dcf.present_value.{period.period}", ValidationSeverity.ERROR,
                "Forecast present value does not reconcile to cash flow and discount factor.",
                ("periods",),
            ))
        expected_forecast_pv += expected_pv
    if result.present_value_of_forecast_cash_flows != expected_forecast_pv:
        issues.append(ValidationIssue(
            "dcf.forecast_total", ValidationSeverity.ERROR,
            "Present value of forecast cash flows does not equal the sum of forecast present values.",
            ("periods", "present_value_of_forecast_cash_flows"),
        ))
    else:
        issues.append(ValidationIssue(
            "dcf.forecast_total", ValidationSeverity.INFO,
            "Present value of forecast cash flows reconciles to the period schedule.",
            ("periods", "present_value_of_forecast_cash_flows"),
        ))
    if result.periods[-1].free_cash_flow <= _ZERO:
        issues.append(ValidationIssue(
            "dcf.non_positive_terminal_cash_flow", ValidationSeverity.ERROR,
            "The terminal-year free cash flow must be positive for the Gordon-growth model.",
            ("periods",),
        ))
    expected_next_fcf = result.periods[-1].free_cash_flow * (_ONE + result.terminal_growth_rate)
    expected_terminal = expected_next_fcf / (result.wacc - result.terminal_growth_rate)
    expected_terminal_pv = expected_terminal / ((_ONE + result.wacc) ** len(result.periods))
    for code, actual, expected, message in (
        ("dcf.next_year_fcf", result.next_year_free_cash_flow, expected_next_fcf, "Next-year free cash flow does not reconcile to terminal growth."),
        ("dcf.terminal_value", result.terminal_value, expected_terminal, "Terminal value does not reconcile to Gordon growth."),
        ("dcf.terminal_pv", result.terminal_value_present_value, expected_terminal_pv, "Present value of terminal value does not reconcile."),
    ):
        issues.append(ValidationIssue(
            code, ValidationSeverity.INFO if actual == expected else ValidationSeverity.ERROR,
            message.replace("does not reconcile", "reconciles") if actual == expected else message,
            ("wacc", "terminal_growth_rate", "periods"),
        ))
    expected_ev = expected_forecast_pv + expected_terminal_pv
    expected_equity = expected_ev - result.net_debt - result.other_claims + result.non_operating_assets
    expected_per_share = expected_equity / result.diluted_shares
    for code, actual, expected, message in (
        ("dcf.enterprise_value", result.enterprise_value, expected_ev, "Enterprise value does not reconcile to forecast and terminal present values."),
        ("dcf.equity_bridge", result.equity_value, expected_equity, "Equity value does not reconcile to enterprise value and claims/assets."),
        ("dcf.value_per_share", result.value_per_share, expected_per_share, "Value per share does not reconcile to equity value and diluted shares."),
    ):
        issues.append(ValidationIssue(
            code, ValidationSeverity.INFO if actual == expected else ValidationSeverity.ERROR,
            message.replace("does not reconcile", "reconciles") if actual == expected else message,
            ("enterprise_value", "net_debt", "other_claims", "non_operating_assets", "diluted_shares"),
        ))
    if result.wacc <= result.terminal_growth_rate:
        issues.append(ValidationIssue(
            "dcf.terminal_growth_condition", ValidationSeverity.ERROR,
            "WACC must exceed terminal growth for a finite Gordon-growth terminal value.",
            ("wacc", "terminal_growth_rate"),
        ))
    else:
        issues.append(ValidationIssue(
            "dcf.terminal_growth_condition", ValidationSeverity.INFO,
            "WACC exceeds terminal growth; the Gordon-growth denominator is positive.",
            ("wacc", "terminal_growth_rate"),
        ))
    return _report("Discounted cash flow", issues)
