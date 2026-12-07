"""Deterministic dividend-discount valuation models.

Dividends are per-share amounts in one currency. Rates are annual decimal
fractions. All explicit dividends occur at year-end. No dividend forecast,
growth assumption, or market data is inferred by this module.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from .cost_of_capital import CalculationInputError, _finite_decimal

METHOD_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class DDMPeriodResult:
    period: int
    dividend_per_share: Decimal
    discount_factor: Decimal
    present_value: Decimal


@dataclass(frozen=True, slots=True)
class DDMResult:
    model: str
    periods: tuple[DDMPeriodResult, ...]
    next_dividend_per_share: Decimal
    terminal_value: Decimal
    terminal_value_present_value: Decimal
    present_value_of_explicit_dividends: Decimal
    value_per_share: Decimal
    cost_of_equity: Decimal
    terminal_growth_rate: Decimal
    method_version: str = METHOD_VERSION


def calculate_gordon_growth_ddm(
    *,
    next_dividend_per_share: Decimal,
    cost_of_equity: Decimal,
    perpetual_growth_rate: Decimal,
) -> DDMResult:
    """Calculate the constant-growth model: P0 = D1 / (Ke - g)."""
    dividend = _finite_decimal("next_dividend_per_share", next_dividend_per_share)
    required_return = _finite_decimal("cost_of_equity", cost_of_equity)
    growth = _finite_decimal("perpetual_growth_rate", perpetual_growth_rate)

    _validate_rates(required_return, growth)
    if dividend < 0:
        raise CalculationInputError("Next dividend per share cannot be negative.")

    value = dividend / (required_return - growth)
    return DDMResult(
        model="gordon_growth",
        periods=(),
        next_dividend_per_share=dividend,
        terminal_value=value,
        terminal_value_present_value=value,
        present_value_of_explicit_dividends=Decimal("0"),
        value_per_share=value,
        cost_of_equity=required_return,
        terminal_growth_rate=growth,
    )


def calculate_multistage_ddm(
    *,
    forecast_dividends_per_share: Sequence[Decimal],
    cost_of_equity: Decimal,
    terminal_growth_rate: Decimal,
) -> DDMResult:
    """Value explicit annual dividends plus a Gordon-growth terminal value.

    Forecast dividends are D1 through Dn. The terminal value is measured at
    year n using D(n+1) = Dn * (1 + g), then discounted by n full years.
    """
    required_return = _finite_decimal("cost_of_equity", cost_of_equity)
    growth = _finite_decimal("terminal_growth_rate", terminal_growth_rate)
    _validate_rates(required_return, growth)

    if not forecast_dividends_per_share:
        raise CalculationInputError("At least one explicit forecast dividend is required.")

    dividends = tuple(
        _finite_decimal(f"forecast_dividends_per_share[{index}]", dividend)
        for index, dividend in enumerate(forecast_dividends_per_share)
    )
    if any(dividend < 0 for dividend in dividends):
        raise CalculationInputError("Forecast dividends per share cannot be negative.")
    if dividends[-1] <= 0:
        raise CalculationInputError(
            "Final explicit dividend must be positive for a Gordon-growth terminal value."
        )

    periods: list[DDMPeriodResult] = []
    pv_explicit = Decimal("0")
    for period, dividend in enumerate(dividends, start=1):
        discount_factor = Decimal("1") / (
            (Decimal("1") + required_return) ** period
        )
        present_value = dividend * discount_factor
        periods.append(
            DDMPeriodResult(
                period=period,
                dividend_per_share=dividend,
                discount_factor=discount_factor,
                present_value=present_value,
            )
        )
        pv_explicit += present_value

    next_dividend = dividends[-1] * (Decimal("1") + growth)
    terminal_value = next_dividend / (required_return - growth)
    terminal_discount_factor = Decimal("1") / (
        (Decimal("1") + required_return) ** len(dividends)
    )
    pv_terminal = terminal_value * terminal_discount_factor
    intrinsic_value = pv_explicit + pv_terminal

    return DDMResult(
        model="multistage",
        periods=tuple(periods),
        next_dividend_per_share=next_dividend,
        terminal_value=terminal_value,
        terminal_value_present_value=pv_terminal,
        present_value_of_explicit_dividends=pv_explicit,
        value_per_share=intrinsic_value,
        cost_of_equity=required_return,
        terminal_growth_rate=growth,
    )


def _validate_rates(cost_of_equity: Decimal, growth: Decimal) -> None:
    if cost_of_equity <= 0:
        raise CalculationInputError("Cost of equity must be greater than zero.")
    if growth <= Decimal("-1"):
        raise CalculationInputError("Growth rate must be greater than -100%.")
    if cost_of_equity <= growth:
        raise CalculationInputError(
            "Cost of equity must be greater than the perpetual growth rate."
        )
