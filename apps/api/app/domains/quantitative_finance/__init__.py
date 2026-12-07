"""Deterministic quantitative finance calculations for TEI."""

from .discounted_cash_flow import DCFResult, calculate_dcf

from .cost_of_capital import (
    CAPMResult,
    WACCResult,
    calculate_capm,
    calculate_wacc,
)

__all__ = [
    "CAPMResult",
    "WACCResult",
    "calculate_capm",
    "calculate_wacc",
    "DCFResult",
    "calculate_dcf",
]
