from datetime import date
from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.equity_liquidity import (
    LiquidityObservation,
    calculate_equity_liquidity,
)

D = Decimal


def obs(day: int, ret: str, value: str, volume: str) -> LiquidityObservation:
    return LiquidityObservation(
        session_date=date(2026, 1, day),
        simple_return=D(ret),
        traded_value=D(value),
        traded_volume=D(volume),
    )


def test_liquidity_metrics_include_explicit_zero_trading_sessions() -> None:
    result = calculate_equity_liquidity(
        observations=(
            obs(2, "0.02", "2000000", "1000"),
            obs(3, "0", "0", "0"),
            obs(4, "-0.01", "1000000", "500"),
            obs(5, "0.03", "3000000", "1500"),
        ),
        shares_outstanding=D("10000"),
    )

    assert result.observation_count == 4
    assert result.trading_day_count == 3
    assert result.zero_trading_day_count == 1
    assert result.zero_trading_day_ratio == D("0.25")
    assert result.total_traded_value == D("6000000")
    assert result.average_traded_value_per_session == D("1500000")
    assert result.median_traded_value_on_trading_days == D("2000000")
    assert result.average_amihud_illiquidity_per_tzs_million == D("0.02")
    assert result.average_daily_turnover == D("0.075")


def test_liquidity_returns_none_for_amihud_when_no_sessions_trade() -> None:
    result = calculate_equity_liquidity(
        observations=(obs(1, "0", "0", "0"), obs(2, "0", "0", "0"))
    )

    assert result.trading_day_count == 0
    assert result.average_amihud_illiquidity_per_tzs_million is None
    assert result.median_traded_value_on_trading_days == D("0")
    assert result.average_daily_turnover is None


def test_liquidity_rejects_inconsistent_zero_value_and_volume() -> None:
    with pytest.raises(CalculationInputError, match="both be zero"):
        calculate_equity_liquidity(observations=(obs(1, "0", "100", "0"),))


def test_liquidity_rejects_unsorted_or_duplicate_sessions() -> None:
    with pytest.raises(CalculationInputError, match="strictly ascending"):
        calculate_equity_liquidity(
            observations=(obs(2, "0", "10", "1"), obs(1, "0", "10", "1"))
        )
    with pytest.raises(CalculationInputError, match="strictly ascending"):
        calculate_equity_liquidity(
            observations=(obs(1, "0", "10", "1"), obs(1, "0", "10", "1"))
        )


def test_liquidity_rejects_invalid_returns_values_and_shares() -> None:
    with pytest.raises(CalculationInputError, match="less than -1"):
        calculate_equity_liquidity(observations=(obs(1, "-1.1", "10", "1"),))
    with pytest.raises(CalculationInputError, match="cannot be negative"):
        calculate_equity_liquidity(observations=(obs(1, "0", "-10", "-1"),))
    with pytest.raises(CalculationInputError, match="must be positive"):
        calculate_equity_liquidity(
            observations=(obs(1, "0", "10", "1"),), shares_outstanding=D("0")
        )


def test_liquidity_requires_decimal_inputs() -> None:
    bad = LiquidityObservation(
        session_date=date(2026, 1, 1),
        simple_return=0.01,  # type: ignore[arg-type]
        traded_value=D("10"),
        traded_volume=D("1"),
    )
    with pytest.raises(CalculationInputError, match="Decimal"):
        calculate_equity_liquidity(observations=(bad,))
