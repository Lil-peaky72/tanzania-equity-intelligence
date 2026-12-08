"""Independent float/bisection benchmarks for dated money-weighted returns.

These checks deliberately use a different numerical approach from the
production Decimal bisection implementation and verify the documented
actual-days/365 convention.
"""
from datetime import date
from decimal import Decimal
from math import isclose, pow

from app.domains.quantitative_finance.money_weighted_returns import (
    DatedCashFlow,
    calculate_money_weighted_return,
)

D = Decimal


def independent_xirr_bisection(flows: tuple[tuple[date, float], ...]) -> float:
    """Solve XIRR with ordinary float NPV and a broad independent bisection."""
    start = min(day for day, _ in flows)

    def npv(rate: float) -> float:
        return sum(
            amount / pow(1.0 + rate, (day - start).days / 365.0)
            for day, amount in flows
        )

    lower, upper = -0.999999, 1.0
    lower_value, upper_value = npv(lower), npv(upper)
    while lower_value * upper_value > 0 and upper < 1_000_000:
        upper = upper * 2.0 + 1.0
        upper_value = npv(upper)
    assert lower_value * upper_value < 0, "independent benchmark must bracket one root"

    for _ in range(256):
        midpoint = (lower + upper) / 2.0
        midpoint_value = npv(midpoint)
        if abs(midpoint_value) < 1e-12 or abs(upper - lower) < 1e-14:
            return midpoint
        if lower_value * midpoint_value > 0:
            lower, lower_value = midpoint, midpoint_value
        else:
            upper, upper_value = midpoint, midpoint_value
    return (lower + upper) / 2.0


def test_two_cash_flow_irregular_period_matches_closed_form_root() -> None:
    start, end = date(2024, 1, 1), date(2025, 7, 1)
    elapsed_days = (end - start).days
    expected = pow(1.30, 365.0 / elapsed_days) - 1.0

    result = calculate_money_weighted_return((
        DatedCashFlow(start, D("-100")),
        DatedCashFlow(end, D("130")),
    ))

    assert result.elapsed_days == elapsed_days
    assert isclose(float(result.annualized_xirr), expected, rel_tol=1e-13, abs_tol=1e-13)
    assert abs(result.since_inception_return - D("0.30")) < D("1e-25")


def test_multi_contribution_irregular_xirr_matches_independent_float_solver() -> None:
    flows = (
        (date(2024, 1, 1), -1000.0),
        (date(2024, 4, 15), -250.0),
        (date(2024, 12, 31), -300.0),
        (date(2025, 8, 30), 1800.0),
    )
    expected = independent_xirr_bisection(flows)
    result = calculate_money_weighted_return(tuple(
        DatedCashFlow(day, D(str(amount))) for day, amount in flows
    ))

    assert result.cash_flow_count == len(flows)
    assert isclose(float(result.annualized_xirr), expected, rel_tol=1e-12, abs_tol=1e-12)


def test_leap_year_elapsed_days_still_use_the_documented_365_day_basis() -> None:
    start, end = date(2024, 1, 1), date(2025, 1, 1)
    assert (end - start).days == 366
    expected = pow(1.10, 365.0 / 366.0) - 1.0

    result = calculate_money_weighted_return((
        DatedCashFlow(start, D("-100")),
        DatedCashFlow(end, D("110")),
    ))

    assert result.day_count_basis == 365
    assert result.elapsed_days == 366
    assert isclose(float(result.annualized_xirr), expected, rel_tol=1e-13, abs_tol=1e-13)
    assert abs(result.since_inception_return - D("0.10")) < D("1e-25")
