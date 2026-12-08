"""Deterministic equity liquidity diagnostics from observed trading sessions.

Inputs must already be aligned to the same exchange sessions and currency.
No prices, quotes, spreads, or missing sessions are inferred by this module.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from statistics import median
from typing import Sequence

from .cost_of_capital import CalculationInputError, _finite_decimal

METHOD_VERSION = "1.0.0"
_ZERO = Decimal("0")
_ONE = Decimal("1")
_MILLION = Decimal("1000000")


@dataclass(frozen=True, slots=True)
class LiquidityObservation:
    session_date: date
    simple_return: Decimal
    traded_value: Decimal
    traded_volume: Decimal


@dataclass(frozen=True, slots=True)
class EquityLiquidityResult:
    observation_count: int
    trading_day_count: int
    zero_trading_day_count: int
    zero_trading_day_ratio: Decimal
    total_traded_value: Decimal
    average_traded_value_per_session: Decimal
    median_traded_value_on_trading_days: Decimal
    average_amihud_illiquidity_per_tzs_million: Decimal | None
    average_daily_turnover: Decimal | None
    shares_outstanding: Decimal | None
    method_version: str = METHOD_VERSION


def calculate_equity_liquidity(
    *,
    observations: Sequence[LiquidityObservation],
    shares_outstanding: Decimal | None = None,
) -> EquityLiquidityResult:
    """Calculate observed-session liquidity diagnostics.

    Amihud is the arithmetic mean of |simple return| divided by traded value
    measured in TZS millions, calculated only on sessions with positive value.
    Average daily turnover is mean(traded volume / shares outstanding) across
    all supplied sessions, including zero-volume sessions.

    The caller must supply every intended exchange session in chronological
    order, including explicit zero-trading sessions. A missing session is not
    equivalent to a zero-trading session. All values must use one currency,
    share unit, and observation frequency.
    """
    if isinstance(observations, (str, bytes)) or not observations:
        raise CalculationInputError("observations must contain at least one session.")

    normalized: list[tuple[date, Decimal, Decimal, Decimal]] = []
    previous_date: date | None = None
    for index, item in enumerate(observations):
        if not isinstance(item, LiquidityObservation):
            raise CalculationInputError(
                f"observations[{index}] must be a LiquidityObservation."
            )
        if not isinstance(item.session_date, date):
            raise CalculationInputError(f"observations[{index}].session_date must be a date.")
        if previous_date is not None and item.session_date <= previous_date:
            raise CalculationInputError("Session dates must be unique and strictly ascending.")
        previous_date = item.session_date

        simple_return = _finite_decimal(
            f"observations[{index}].simple_return", item.simple_return
        )
        traded_value = _finite_decimal(
            f"observations[{index}].traded_value", item.traded_value
        )
        traded_volume = _finite_decimal(
            f"observations[{index}].traded_volume", item.traded_volume
        )
        if simple_return < -_ONE:
            raise CalculationInputError("Simple returns cannot be less than -1.")
        if traded_value < _ZERO or traded_volume < _ZERO:
            raise CalculationInputError("Traded value and volume cannot be negative.")
        if (traded_value == _ZERO) != (traded_volume == _ZERO):
            raise CalculationInputError(
                "Traded value and volume must both be zero or both be positive."
            )
        normalized.append((item.session_date, simple_return, traded_value, traded_volume))

    shares: Decimal | None = None
    if shares_outstanding is not None:
        shares = _finite_decimal("shares_outstanding", shares_outstanding)
        if shares <= _ZERO:
            raise CalculationInputError("shares_outstanding must be positive.")

    trading = [row for row in normalized if row[2] > _ZERO]
    zero_days = len(normalized) - len(trading)
    total_value = sum((row[2] for row in normalized), _ZERO)
    average_value = total_value / Decimal(len(normalized))
    median_value = (
        Decimal(str(median(row[2] for row in trading))) if trading else _ZERO
    )

    amihud = (
        sum(
            (abs(row[1]) / (row[2] / _MILLION) for row in trading),
            _ZERO,
        ) / Decimal(len(trading))
        if trading
        else None
    )
    average_turnover = (
        sum((row[3] / shares for row in normalized), _ZERO)
        / Decimal(len(normalized))
        if shares is not None
        else None
    )

    return EquityLiquidityResult(
        observation_count=len(normalized),
        trading_day_count=len(trading),
        zero_trading_day_count=zero_days,
        zero_trading_day_ratio=Decimal(zero_days) / Decimal(len(normalized)),
        total_traded_value=total_value,
        average_traded_value_per_session=average_value,
        median_traded_value_on_trading_days=median_value,
        average_amihud_illiquidity_per_tzs_million=amihud,
        average_daily_turnover=average_turnover,
        shares_outstanding=shares,
    )
