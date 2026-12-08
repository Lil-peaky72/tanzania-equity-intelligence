"""Validation adapters for portfolio and fixed-income calculation results.

These adapters reuse the unified validation report and never mutate calculation
outputs. They are intentionally separate from pricing/analytics engines so
validation cannot change a model's numerical result.
"""
from decimal import Decimal

from .cost_of_capital import CalculationInputError, _finite_decimal
from .model_validation import (
    ModelValidationReport,
    ValidationSeverity,
    ValidationIssue,
    _report,
)

_ZERO = Decimal("0")
_ONE = Decimal("1")
_BPS = Decimal("0.0001")


def validate_portfolio_risk_result(result) -> ModelValidationReport:
    """Reconcile portfolio weights, variance and Euler risk attribution."""
    required = (
        "asset_ids", "weights", "expected_return", "variance",
        "standard_deviation", "component_contributions",
        "covariance_matrix",
    )
    if any(not hasattr(result, name) for name in required):
        raise CalculationInputError("result is not a supported portfolio risk result.")
    issues = []
    asset_ids = tuple(result.asset_ids)
    weights = tuple(value for _, value in result.weights)
    components = tuple(value for _, value in result.component_contributions)
    variance = _finite_decimal("variance", result.variance)
    deviation = _finite_decimal("standard_deviation", result.standard_deviation)
    expected_return = _finite_decimal("expected_return", result.expected_return)

    if not asset_ids or len(weights) != len(asset_ids) or len(components) != len(asset_ids):
        return _report("Portfolio risk", [ValidationIssue(
            "portfolio.result_dimensions", ValidationSeverity.ERROR,
            "Portfolio asset, weight and contribution dimensions do not agree.",
            ("asset_ids", "weights", "component_contributions"),
        )])
    for index, value in enumerate(weights):
        _finite_decimal(f"weights[{index}]", value)
    for index, value in enumerate(components):
        _finite_decimal(f"component_contributions[{index}]", value)

    weight_total = sum(weights, _ZERO)
    issues.append(ValidationIssue(
        "portfolio.weights_sum",
        ValidationSeverity.INFO if weight_total == _ONE else ValidationSeverity.ERROR,
        "Portfolio weights sum to 100%." if weight_total == _ONE
        else f"Portfolio weights sum to {weight_total}, not 1.",
        ("weights",),
    ))
    if variance < _ZERO or deviation < _ZERO:
        issues.append(ValidationIssue(
            "portfolio.negative_risk_measure", ValidationSeverity.ERROR,
            "Portfolio variance and standard deviation cannot be negative.",
            ("variance", "standard_deviation"),
        ))
    else:
        expected_deviation = variance.sqrt()
        issues.append(ValidationIssue(
            "portfolio.volatility_reconciliation",
            ValidationSeverity.INFO if deviation == expected_deviation else ValidationSeverity.ERROR,
            "Portfolio standard deviation reconciles to the square root of variance."
            if deviation == expected_deviation
            else "Portfolio standard deviation does not reconcile to the square root of variance.",
            ("variance", "standard_deviation"),
        ))

    if deviation > _ZERO:
        component_total = sum(components, _ZERO)
        issues.append(ValidationIssue(
            "portfolio.euler_contributions",
            ValidationSeverity.INFO if component_total == deviation else ValidationSeverity.ERROR,
            "Euler component risk contributions sum to portfolio volatility."
            if component_total == deviation
            else "Euler component risk contributions do not sum to portfolio volatility.",
            ("component_contributions", "standard_deviation"),
        ))
    else:
        issues.append(ValidationIssue(
            "portfolio.zero_volatility",
            ValidationSeverity.WARNING,
            "Portfolio volatility is zero; marginal risk attribution may be undefined.",
            ("standard_deviation",),
        ))

    covariance = result.covariance_matrix
    matrix = getattr(covariance, "values", None)
    if matrix is None:
        issues.append(ValidationIssue(
            "portfolio.covariance_missing", ValidationSeverity.WARNING,
            "Covariance matrix was unavailable for an independent structural review.",
            ("covariance_matrix",),
        ))
    else:
        size = len(asset_ids)
        if len(matrix) != size or any(len(row) != size for row in matrix):
            issues.append(ValidationIssue(
                "portfolio.covariance_dimensions", ValidationSeverity.ERROR,
                "Covariance matrix dimensions do not match the portfolio assets.",
                ("covariance_matrix", "asset_ids"),
            ))
        else:
            symmetric = all(matrix[i][j] == matrix[j][i]
                            for i in range(size) for j in range(size))
            issues.append(ValidationIssue(
                "portfolio.covariance_symmetry",
                ValidationSeverity.INFO if symmetric else ValidationSeverity.ERROR,
                "Covariance matrix is symmetric." if symmetric
                else "Covariance matrix is not symmetric.",
                ("covariance_matrix",),
            ))
            diagonal_valid = all(_finite_decimal(f"covariance[{i}][{i}]", matrix[i][i]) >= _ZERO
                                 for i in range(size))
            issues.append(ValidationIssue(
                "portfolio.covariance_diagonal",
                ValidationSeverity.INFO if diagonal_valid else ValidationSeverity.ERROR,
                "Covariance diagonal variances are non-negative." if diagonal_valid
                else "Covariance matrix contains a negative variance on its diagonal.",
                ("covariance_matrix",),
            ))
    return _report("Portfolio risk", issues)


def validate_bond_price_result(result) -> ModelValidationReport:
    """Reconcile explicit discounted cash flows to the reported dirty price."""
    required = ("settlement_date", "annual_effective_yield", "dirty_price",
                "discounted_cash_flows")
    if any(not hasattr(result, name) for name in required):
        raise CalculationInputError("result is not a supported bond price result.")
    yield_rate = _finite_decimal("annual_effective_yield", result.annual_effective_yield)
    price = _finite_decimal("dirty_price", result.dirty_price)
    if yield_rate <= Decimal("-1"):
        return _report("Bond pricing", [ValidationIssue(
            "bond.yield_domain", ValidationSeverity.ERROR,
            "Annual-effective yield must be greater than -100%.",
            ("annual_effective_yield",),
        )])
    issues = []
    cash_flows = tuple(result.discounted_cash_flows)
    if not cash_flows:
        return _report("Bond pricing", [ValidationIssue(
            "bond.cash_flows_missing", ValidationSeverity.ERROR,
            "Bond pricing result has no discounted cash flows.",
            ("discounted_cash_flows",),
        )])
    total = _ZERO
    previous_date = result.settlement_date
    for index, flow in enumerate(cash_flows):
        amount = _finite_decimal(f"cash_flows[{index}].amount", flow.amount)
        time = _finite_decimal(f"cash_flows[{index}].year_fraction", flow.year_fraction)
        pv = _finite_decimal(f"cash_flows[{index}].present_value", flow.present_value)
        if flow.payment_date <= previous_date or amount <= _ZERO or time <= _ZERO:
            issues.append(ValidationIssue(
                f"bond.cash_flow_domain.{index}", ValidationSeverity.ERROR,
                "Cash flows must be positive, future-dated and have positive year fractions.",
                ("discounted_cash_flows",),
            ))
        expected_pv = amount / ((_ONE + yield_rate) ** time)
        issues.append(ValidationIssue(
            f"bond.present_value.{index}",
            ValidationSeverity.INFO if pv == expected_pv else ValidationSeverity.ERROR,
            "Cash-flow present value reconciles to yield and year fraction."
            if pv == expected_pv else "Cash-flow present value does not reconcile to yield and year fraction.",
            (f"discounted_cash_flows[{index}]", "annual_effective_yield"),
        ))
        total += pv
        previous_date = flow.payment_date
    issues.append(ValidationIssue(
        "bond.dirty_price_total",
        ValidationSeverity.INFO if total == price else ValidationSeverity.ERROR,
        "Dirty price equals the sum of discounted cash flows."
        if total == price else "Dirty price does not equal the sum of discounted cash flows.",
        ("dirty_price", "discounted_cash_flows"),
    ))
    return _report("Bond pricing", issues)


def validate_ytm_result(result, *, price_tolerance: Decimal = Decimal("1e-18")) -> ModelValidationReport:
    """Check YTM solver residual and reported repricing."""
    required = ("dirty_price", "repriced_dirty_price", "price_residual",
                "annual_effective_yield", "iterations")
    if any(not hasattr(result, name) for name in required):
        raise CalculationInputError("result is not a supported YTM result.")
    tolerance = _finite_decimal("price_tolerance", price_tolerance)
    if tolerance <= _ZERO:
        raise CalculationInputError("price_tolerance must be positive.")
    target = _finite_decimal("dirty_price", result.dirty_price)
    repriced = _finite_decimal("repriced_dirty_price", result.repriced_dirty_price)
    residual = _finite_decimal("price_residual", result.price_residual)
    expected = repriced - target
    issues = [ValidationIssue(
        "ytm.price_residual",
        ValidationSeverity.INFO if residual == expected else ValidationSeverity.ERROR,
        "Reported YTM price residual reconciles to repriced less target price."
        if residual == expected else "Reported YTM price residual is inconsistent with the repriced price.",
        ("dirty_price", "repriced_dirty_price", "price_residual"),
    )]
    issues.append(ValidationIssue(
        "ytm.solver_tolerance",
        ValidationSeverity.INFO if abs(residual) <= tolerance else ValidationSeverity.WARNING,
        "YTM repricing is within the requested validation tolerance."
        if abs(residual) <= tolerance else "YTM repricing residual exceeds the validation tolerance.",
        ("price_residual",),
    ))
    if result.iterations < 1:
        issues.append(ValidationIssue(
            "ytm.iterations", ValidationSeverity.ERROR,
            "YTM solver iteration count must be positive.", ("iterations",),
        ))
    return _report("Yield to maturity", issues)


def validate_bond_risk_measures_result(result) -> ModelValidationReport:
    """Check domain and sign conventions for duration, convexity and DV01."""
    required = ("annual_effective_yield", "dirty_price", "macaulay_duration",
                "modified_duration", "convexity", "dv01")
    if any(not hasattr(result, name) for name in required):
        raise CalculationInputError("result is not a supported bond risk-measures result.")
    values = {name: _finite_decimal(name, getattr(result, name)) for name in required}
    issues = []
    if values["dirty_price"] <= _ZERO:
        issues.append(ValidationIssue("bond_risk.price", ValidationSeverity.ERROR,
            "Dirty price must be positive.", ("dirty_price",)))
    if values["annual_effective_yield"] <= Decimal("-1"):
        return _report("Bond risk measures", issues + [ValidationIssue(
            "bond_risk.yield_domain", ValidationSeverity.ERROR,
            "Annual-effective yield must be greater than -100%.", ("annual_effective_yield",)
        )])
    for name in ("macaulay_duration", "modified_duration", "convexity", "dv01"):
        issues.append(ValidationIssue(
            f"bond_risk.nonnegative.{name}",
            ValidationSeverity.INFO if values[name] >= _ZERO else ValidationSeverity.ERROR,
            f"{name.replace('_', ' ').capitalize()} is non-negative."
            if values[name] >= _ZERO else f"{name.replace('_', ' ').capitalize()} is negative.",
            (name,),
        ))
    expected_modified = values["macaulay_duration"] / (_ONE + values["annual_effective_yield"])
    issues.append(ValidationIssue(
        "bond_risk.modified_duration",
        ValidationSeverity.INFO if values["modified_duration"] == expected_modified else ValidationSeverity.ERROR,
        "Modified duration reconciles to Macaulay duration divided by (1 + yield)."
        if values["modified_duration"] == expected_modified
        else "Modified duration does not reconcile to Macaulay duration divided by (1 + yield).",
        ("macaulay_duration", "modified_duration", "annual_effective_yield"),
    ))
    return _report("Bond risk measures", issues)


def validate_credit_spread_risk_result(result) -> ModelValidationReport:
    """Reconcile spread decomposition, CS01 and scenario price changes."""
    required = ("reference_yield", "initial_credit_spread", "base_yield",
                "base_dirty_price", "cs01", "spread_duration", "scenarios")
    if any(not hasattr(result, name) for name in required):
        raise CalculationInputError("result is not a supported credit-spread risk result.")
    reference = _finite_decimal("reference_yield", result.reference_yield)
    spread = _finite_decimal("initial_credit_spread", result.initial_credit_spread)
    base_yield = _finite_decimal("base_yield", result.base_yield)
    price = _finite_decimal("base_dirty_price", result.base_dirty_price)
    cs01 = _finite_decimal("cs01", result.cs01)
    duration = _finite_decimal("spread_duration", result.spread_duration)
    issues = [ValidationIssue(
        "credit_spread.base_yield",
        ValidationSeverity.INFO if base_yield == reference + spread else ValidationSeverity.ERROR,
        "Base yield equals reference yield plus initial spread."
        if base_yield == reference + spread else "Base yield does not equal reference yield plus initial spread.",
        ("reference_yield", "initial_credit_spread", "base_yield"),
    )]
    expected_duration = cs01 / (price * _BPS) if price > _ZERO else _ZERO
    issues.append(ValidationIssue(
        "credit_spread.spread_duration",
        ValidationSeverity.INFO if price > _ZERO and duration == expected_duration else ValidationSeverity.ERROR,
        "Spread duration reconciles to CS01 divided by price times one basis point."
        if price > _ZERO and duration == expected_duration
        else "Spread duration does not reconcile to CS01 and base price.",
        ("cs01", "base_dirty_price", "spread_duration"),
    ))
    if cs01 < _ZERO or price <= _ZERO:
        issues.append(ValidationIssue(
            "credit_spread.domain", ValidationSeverity.ERROR,
            "CS01 must be non-negative and base dirty price must be positive.",
            ("cs01", "base_dirty_price"),
        ))
    for index, scenario in enumerate(result.scenarios):
        stressed_yield = _finite_decimal(f"scenarios[{index}].stressed_yield", scenario.stressed_yield)
        stressed_price = _finite_decimal(f"scenarios[{index}].stressed_dirty_price", scenario.stressed_dirty_price)
        change = _finite_decimal(f"scenarios[{index}].price_change", scenario.price_change)
        expected_yield = base_yield + _finite_decimal(f"scenarios[{index}].spread_change", scenario.spread_change)
        issues.append(ValidationIssue(
            f"credit_spread.scenario_yield.{index}",
            ValidationSeverity.INFO if stressed_yield == expected_yield else ValidationSeverity.ERROR,
            "Scenario yield reconciles to base yield plus spread shock."
            if stressed_yield == expected_yield else "Scenario yield does not reconcile to base yield plus spread shock.",
            (f"scenarios[{index}]",),
        ))
        issues.append(ValidationIssue(
            f"credit_spread.scenario_price_change.{index}",
            ValidationSeverity.INFO if change == stressed_price - price else ValidationSeverity.ERROR,
            "Scenario price change reconciles to stressed less base price."
            if change == stressed_price - price else "Scenario price change does not reconcile to stressed less base price.",
            (f"scenarios[{index}]", "base_dirty_price"),
        ))
    return _report("Credit spread risk", issues)
