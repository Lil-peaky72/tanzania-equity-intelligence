"""Deterministic quantitative finance calculations for TEI."""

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
]
