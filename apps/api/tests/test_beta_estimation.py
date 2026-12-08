from decimal import Decimal

import pytest

from app.domains.quantitative_finance.beta_estimation import (
    estimate_thin_trading_beta,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal


def test_dimson_beta_recovers_known_lag_current_lead_coefficients() -> None:
    market = tuple(
        D(value)
        for value in (
            "0.01", "0.03", "-0.02", "0.04", "-0.01", "0.02",
            "0.05", "-0.03", "0.015", "0.025", "-0.015", "0.035",
        )
    )
    asset = [D("0.01")] * len(market)
    for index in range(1, len(market) - 1):
        asset[index] = (
            D("0.001")
            + D("0.5") * market[index - 1]
            + D("1.2") * market[index]
            + D("0.3") * market[index + 1]
        )

    result = estimate_thin_trading_beta(
        asset_returns=tuple(asset), market_returns=market
    )

    assert result.observation_count == len(market)
    assert result.dimson_observation_count == len(market) - 2
    assert abs(result.dimson_beta - D("2.0")) < D("1e-20")
    assert result.method_version == "1.0.0"


def test_beta_estimator_reports_ols_and_scholes_williams_separately() -> None:
    market = tuple(
        D(value)
        for value in ("0.01", "0.03", "-0.02", "0.04", "-0.01", "0.02", "0.05", "-0.03")
    )
    asset = tuple(
        D("0.002") + D("1.4") * value
        for value in market
    )

    result = estimate_thin_trading_beta(
        asset_returns=asset, market_returns=market
    )

    assert abs(result.ols_beta - D("1.4")) < D("1e-25")
    assert result.scholes_williams_beta.is_finite()
    assert result.market_autocorrelation.is_finite()
    assert result.ols_r_squared <= D("1")


def test_beta_estimator_rejects_unaligned_or_insufficient_series() -> None:
    with pytest.raises(CalculationInputError, match="equal"):
        estimate_thin_trading_beta(
            asset_returns=(D("0.01"), D("0.02"), D("0.03"), D("0.04"), D("0.05"), D("0.06")),
            market_returns=(D("0.01"), D("0.02"), D("0.03"), D("0.04"), D("0.05")),
        )
    with pytest.raises(CalculationInputError, match="At least 6"):
        estimate_thin_trading_beta(
            asset_returns=(D("0.01"), D("0.02"), D("0.03"), D("0.04"), D("0.05")),
            market_returns=(D("0.01"), D("0.03"), D("-0.02"), D("0.04"), D("-0.01")),
        )


def test_beta_estimator_rejects_constant_market_returns() -> None:
    constant = (D("0.01"),) * 8
    asset = (D("0.02"), D("0.01"), D("0.03"), D("0.02"), D("0.01"), D("0.04"), D("0.03"), D("0.02"))
    with pytest.raises(CalculationInputError, match="positive sample variance"):
        estimate_thin_trading_beta(
            asset_returns=asset, market_returns=constant
        )


def test_beta_estimator_rejects_binary_float_inputs() -> None:
    with pytest.raises(CalculationInputError, match="Decimal"):
        estimate_thin_trading_beta(
            asset_returns=(D("0.01"), D("0.02"), D("0.03"), D("0.04"), D("0.05"), D("0.06")),
            market_returns=(D("0.02"), D("0.01"), D("0.04"), D("0.03"), D("0.05"), 0.06),  # type: ignore[arg-type]
        )
