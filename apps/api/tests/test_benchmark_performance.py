from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.benchmark_performance import (
    calculate_benchmark_performance,
)

D = Decimal


def test_benchmark_performance_matches_independent_hand_calculation() -> None:
    result = calculate_benchmark_performance(
        asset_returns=(D("0.02"), D("0.04"), D("0.06"), D("0.08")),
        benchmark_returns=(D("0.01"), D("0.03"), D("0.05"), D("0.07")),
        risk_free_rate_per_period=D("0.01"),
        periods_per_year=4,
    )
    assert result.asset_arithmetic_mean == D("0.05")
    assert result.benchmark_arithmetic_mean == D("0.04")
    assert result.beta == D("1")
    assert result.jensen_alpha_per_period == D("0.01")
    assert result.tracking_error_annualized == D("0")
    # Identical active return is a constant series, so IR is undefined.
    # This test is replaced by a varying-active-return sample below.


def test_ratios_and_tracking_error_for_varying_active_returns() -> None:
    result = calculate_benchmark_performance(
        asset_returns=(D("0.02"), D("0.05"), D("0.04"), D("0.09")),
        benchmark_returns=(D("0.01"), D("0.03"), D("0.05"), D("0.07")),
        risk_free_rate_per_period=D("0.005"),
        periods_per_year=4,
    )
    assert result.beta > D("0")
    assert result.tracking_error_annualized > D("0")
    assert result.sharpe_ratio_annualized > D("0")
    assert result.sortino_ratio_annualized > D("0")
    assert result.treynor_ratio_annualized > D("0")
    assert result.information_ratio_annualized != D("0")


def test_benchmark_performance_rejects_unaligned_series_and_bad_frequency() -> None:
    with pytest.raises(CalculationInputError, match="equal aligned"):
        calculate_benchmark_performance(
            asset_returns=(D("0.01"), D("0.02")),
            benchmark_returns=(D("0.01"), D("0.02"), D("0.03")),
            risk_free_rate_per_period=D("0"),
            periods_per_year=12,
        )
    with pytest.raises(CalculationInputError, match="integer"):
        calculate_benchmark_performance(
            asset_returns=(D("0.01"), D("0.03"), D("0.02")),
            benchmark_returns=(D("0.02"), D("0.01"), D("0.03")),
            risk_free_rate_per_period=D("0"),
            periods_per_year=12.5,  # type: ignore[arg-type]
        )


def test_benchmark_performance_rejects_zero_benchmark_variance() -> None:
    with pytest.raises(CalculationInputError, match="Benchmark sample variance"):
        calculate_benchmark_performance(
            asset_returns=(D("0.01"), D("0.03"), D("0.02")),
            benchmark_returns=(D("0.02"), D("0.02"), D("0.02")),
            risk_free_rate_per_period=D("0"),
            periods_per_year=12,
        )


def test_benchmark_performance_rejects_undefined_ratio_denominators() -> None:
    with pytest.raises(CalculationInputError, match="Downside deviation"):
        calculate_benchmark_performance(
            asset_returns=(D("0.02"), D("0.03"), D("0.04")),
            benchmark_returns=(D("0.01"), D("0.02"), D("0.03")),
            risk_free_rate_per_period=D("0"),
            periods_per_year=12,
        )
