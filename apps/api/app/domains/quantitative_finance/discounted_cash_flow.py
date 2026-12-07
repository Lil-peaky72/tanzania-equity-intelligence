"""Deterministic enterprise discounted-cash-flow valuation.

All monetary inputs must use one currency and valuation-date basis. Rates are
annual decimal fractions (0.12 means 12%). Forecast cash flows are end-year
FCFF values. The model uses a Gordon-growth terminal value at the end of the
last explicit forecast year and does not perform source-data retrieval.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from .cost_of_capital import CalculationInputError, _finite_decimal

METHOD_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class DCFPeriodResult:
    period: int
    free_cash_flow: Decimal
    discount_factor: Decimal
    present_value: Decimal


@dataclass(frozen=True, slots=True)
class DCFResult:
    periods: tuple[DCFPeriodResult, ...]
    terminal_year_free_cash_flow: Decimal
    terminal_value: Decimal
    terminal_value_present_value: Decimal
    present_value_of_forecast_cash_flows: Decimal
    enterprise_value: Decimal
    net_debt: Decimal
    other_claims: Decimal
    non_operating_assets: Decimal
    equity_value: Decimal
    diluted_shares: Decimal
    value_per_share: Decimal
    wacc: Decimal
    terminal_growth_rate: Decimal
    method_version: str = METHOD_VERSION


def calculate_dcf(
    *,
    forecast_free_cash_flows: Sequence[Decimal],
    wacc: Decimal,
    terminal_growth_rate: Decimal,
    net_debt: Decimal,
    diluted_shares: Decimal,
    other_claims: Decimal = Decimal("0"),
    non_operating_assets: Decimal = Decimal("0"),
) -> DCFResult:
    """Calculate FCFF enterprise DCF with a Gordon-growth terminal value.

    Net debt is debt less cash: positive net debt reduces equity value, while
    net cash (negative net debt) increases it. Other claims reduce equity value;
    non-operating assets increase it. Shares must be on a consistent diluted,
    post-corporate-action basis. No mid-year convention or partial-year stub is
    applied: period 1 is discounted by one full year.

    The terminal-year FCFF must be positive for this Gordon-growth model.
    """
    discount_rate = _finite_decimal("wacc", wacc)
    growth = _finite_decimal("terminal_growth_rate", terminal_growth_rate)
    debt = _finite_decimal("net_debt", net_debt)
    shares = _finite_decimal("diluted_shares", diluted_shares)
    claims = _finite_decimal("other_claims", other_claims)
    assets = _finite_decimal("non_operating_assets", non_operating_assets)

    if not forecast_free_cash_flows:
        raise CalculationInputError("At least one explicit forecast cash flow is required.")
    if discount_rate <= 0:
        raise CalculationInputError("WACC must be greater than zero.")
    if growth <= Decimal("-1"):
        raise CalculationInputError("Terminal growth rate must be greater than -100%.")
    if discount_rate <= growth:
        raise CalculationInputError("WACC must be greater than terminal growth rate.")
    if shares <= 0:
        raise CalculationInputError("Diluted shares must be greater than zero.")

    cash_flows = tuple(
        _finite_decimal(f"forecast_free_cash_flows[{index}]", cash_flow)
        for index, cash_flow in enumerate(forecast_free_cash_flows)
    )
    terminal_year_fcf = cash_flows[-1]
    if terminal_year_fcf <= 0:
        raise CalculationInputError(
            "Terminal-year free cash flow must be positive for Gordon-growth valuation."
        )

    periods: list[DCFPeriodResult] = []
    pv_forecast = Decimal("0")
    for period, cash_flow in enumerate(cash_flows, start=1):
        discount_factor = Decimal("1") / ((Decimal("1") + discount_rate) ** period)
        present_value = cash_flow * discount_factor
        periods.append(
            DCFPeriodResult(
                period=period,
                free_cash_flow=cash_flow,
                discount_factor=discount_factor,
                present_value=present_value,
            )
        )
        pv_forecast += present_value

    terminal_year_fcf = cash_flows[-1] * (Decimal("1") + growth)
    terminal_value = terminal_year_fcf / (discount_rate - growth)
    terminal_discount_factor = Decimal("1") / (
        (Decimal("1") + discount_rate) ** len(cash_flows)
    )
    pv_terminal = terminal_value * terminal_discount_factor
    enterprise_value = pv_forecast + pv_terminal
    equity_value = enterprise_value - debt - claims + assets

    return DCFResult(
        periods=tuple(periods),
        terminal_year_free_cash_flow=terminal_year_fcf,
        terminal_value=terminal_value,
        terminal_value_present_value=pv_terminal,
        present_value_of_forecast_cash_flows=pv_forecast,
        enterprise_value=enterprise_value,
        net_debt=debt,
        other_claims=claims,
        non_operating_assets=assets,
        equity_value=equity_value,
        diluted_shares=shares,
        value_per_share=equity_value / shares,
        wacc=discount_rate,
        terminal_growth_rate=growth,
    )
