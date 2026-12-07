"""Decimal-safe cost-of-capital calculations.

Rates are expressed as decimal fractions (for example, Decimal("0.12") = 12%).
The module is deliberately pure: it performs no I/O, persistence, or data lookup.
"""

from dataclasses import dataclass
from decimal import Decimal

METHOD_VERSION = "1.0.0"


class CalculationInputError(ValueError):
    """Raised when an input violates a documented model requirement."""


def _finite_decimal(name: str, value: Decimal) -> Decimal:
    if not isinstance(value, Decimal):
        raise CalculationInputError(f"{name} must be supplied as Decimal.")
    if not value.is_finite():
        raise CalculationInputError(f"{name} must be finite.")
    return value


@dataclass(frozen=True, slots=True)
class CAPMResult:
    risk_free_rate: Decimal
    beta: Decimal
    equity_risk_premium: Decimal
    cost_of_equity: Decimal
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class WACCResult:
    market_value_of_equity: Decimal
    market_value_of_debt: Decimal
    equity_weight: Decimal
    debt_weight: Decimal
    cost_of_equity: Decimal
    pre_tax_cost_of_debt: Decimal
    corporate_tax_rate: Decimal
    after_tax_cost_of_debt: Decimal
    wacc: Decimal
    method_version: str = METHOD_VERSION


def calculate_capm(
    *,
    risk_free_rate: Decimal,
    beta: Decimal,
    equity_risk_premium: Decimal,
) -> CAPMResult:
    """Calculate Ke = Rf + beta * ERP.

    All rates must use the same currency, market-risk basis, and annual period.
    Beta is dimensionless. Negative beta or ERP values are not silently altered.
    """
    rf = _finite_decimal("risk_free_rate", risk_free_rate)
    beta_value = _finite_decimal("beta", beta)
    erp = _finite_decimal("equity_risk_premium", equity_risk_premium)
    return CAPMResult(
        risk_free_rate=rf,
        beta=beta_value,
        equity_risk_premium=erp,
        cost_of_equity=rf + beta_value * erp,
    )


def calculate_wacc(
    *,
    market_value_of_equity: Decimal,
    market_value_of_debt: Decimal,
    cost_of_equity: Decimal,
    pre_tax_cost_of_debt: Decimal,
    corporate_tax_rate: Decimal,
) -> WACCResult:
    """Calculate market-value WACC for common equity and interest-bearing debt.

    WACC = E/(E+D)*Ke + D/(E+D)*Kd*(1-T).
    Equity and debt values must be non-negative and measured on a consistent
    valuation date and currency basis. Preferred equity and other financing
    classes are outside this version's scope and must not be silently folded in.
    """
    equity = _finite_decimal("market_value_of_equity", market_value_of_equity)
    debt = _finite_decimal("market_value_of_debt", market_value_of_debt)
    ke = _finite_decimal("cost_of_equity", cost_of_equity)
    kd = _finite_decimal("pre_tax_cost_of_debt", pre_tax_cost_of_debt)
    tax = _finite_decimal("corporate_tax_rate", corporate_tax_rate)

    if equity < 0 or debt < 0:
        raise CalculationInputError("Market values of equity and debt cannot be negative.")
    total_capital = equity + debt
    if total_capital <= 0:
        raise CalculationInputError("Total market value of equity and debt must be positive.")
    if kd < 0:
        raise CalculationInputError("Pre-tax cost of debt cannot be negative.")
    if tax < 0 or tax > 1:
        raise CalculationInputError("Corporate tax rate must be between 0 and 1 inclusive.")

    equity_weight = equity / total_capital
    debt_weight = debt / total_capital
    after_tax_cost_of_debt = kd * (Decimal("1") - tax)
    wacc = equity_weight * ke + debt_weight * after_tax_cost_of_debt

    return WACCResult(
        market_value_of_equity=equity,
        market_value_of_debt=debt,
        equity_weight=equity_weight,
        debt_weight=debt_weight,
        cost_of_equity=ke,
        pre_tax_cost_of_debt=kd,
        corporate_tax_rate=tax,
        after_tax_cost_of_debt=after_tax_cost_of_debt,
        wacc=wacc,
    )
