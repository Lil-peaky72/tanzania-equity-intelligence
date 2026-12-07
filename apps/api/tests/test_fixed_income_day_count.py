from datetime import date, datetime
from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.fixed_income.day_count import (
    DayCountConvention,
    calculate_accrued_interest,
    calculate_dirty_price,
    year_fraction,
)

D = Decimal


@pytest.mark.parametrize(
    "convention, expected",
    [
        (DayCountConvention.ACTUAL_360, D(31) / D(360)),
        (DayCountConvention.ACTUAL_365_FIXED, D(31) / D(365)),
        (DayCountConvention.ACTUAL_ACTUAL_ISDA, D(31) / D(365)),
    ],
)
def test_january_month_day_count(convention, expected) -> None:
    assert year_fraction(date(2025, 1, 1), date(2025, 2, 1), convention) == expected


def test_actual_actual_isda_splits_leap_year_boundary() -> None:
    result = year_fraction(
        date(2023, 12, 31), date(2024, 1, 2),
        DayCountConvention.ACTUAL_ACTUAL_ISDA,
    )
    assert result == D(1) / D(365) + D(1) / D(366)


def test_actual_actual_isda_full_leap_year() -> None:
    result = year_fraction(
        date(2024, 1, 1), date(2025, 1, 1),
        DayCountConvention.ACTUAL_ACTUAL_ISDA,
    )
    assert result == D(1)


def test_actual_actual_isda_handles_last_supported_calendar_year() -> None:
    result = year_fraction(
        date(9999, 1, 1), date(9999, 12, 31),
        DayCountConvention.ACTUAL_ACTUAL_ISDA,
    )
    assert result == D(364) / D(365)


@pytest.mark.parametrize(
    "start, end, expected_days",
    [
        (date(2024, 1, 31), date(2024, 2, 29), 29),
        (date(2024, 2, 29), date(2024, 3, 31), 30),
        (date(2025, 2, 28), date(2025, 3, 31), 30),
        (date(2025, 1, 30), date(2025, 2, 28), 28),
        (date(2025, 1, 31), date(2025, 2, 28), 28),
    ],
)
def test_30_360_us_february_and_month_end_rules(start, end, expected_days) -> None:
    result = year_fraction(start, end, DayCountConvention.THIRTY_360_US)
    assert result == D(expected_days) / D(360)


def test_actual_360_and_actual_365_fixed_differ() -> None:
    start, end = date(2025, 1, 1), date(2025, 7, 1)
    act_360 = year_fraction(start, end, DayCountConvention.ACTUAL_360)
    act_365 = year_fraction(start, end, DayCountConvention.ACTUAL_365_FIXED)
    assert act_360 > act_365


def test_zero_length_period_is_zero() -> None:
    day = date(2025, 4, 1)
    assert year_fraction(day, day, DayCountConvention.ACTUAL_360) == D("0")


def test_reversed_dates_are_rejected() -> None:
    with pytest.raises(CalculationInputError, match="earlier"):
        year_fraction(
            date(2025, 2, 1), date(2025, 1, 1),
            DayCountConvention.ACTUAL_360,
        )


def test_timestamp_inputs_are_rejected() -> None:
    with pytest.raises(CalculationInputError, match="not timestamps"):
        year_fraction(
            datetime(2025, 1, 1), date(2025, 2, 1),
            DayCountConvention.ACTUAL_360,
        )


def test_accrued_interest_actual_365_fixed() -> None:
    result = calculate_accrued_interest(
        face_value=D("100000"),
        annual_coupon_rate=D("0.12"),
        previous_coupon_date=date(2025, 1, 1),
        settlement_date=date(2025, 4, 1),
        next_coupon_date=date(2025, 7, 1),
        convention=DayCountConvention.ACTUAL_365_FIXED,
    )
    assert result.accrued_year_fraction == D(90) / D(365)
    assert result.accrued_interest == D("100000") * D("0.12") * D(90) / D(365)


def test_accrued_interest_is_zero_on_previous_coupon_date() -> None:
    result = calculate_accrued_interest(
        face_value=D("1000"),
        annual_coupon_rate=D("0.10"),
        previous_coupon_date=date(2025, 1, 1),
        settlement_date=date(2025, 1, 1),
        next_coupon_date=date(2025, 7, 1),
        convention=DayCountConvention.ACTUAL_360,
    )
    assert result.accrued_interest == D("0")


def test_settlement_on_next_coupon_date_is_rejected() -> None:
    with pytest.raises(CalculationInputError, match="earlier than the next coupon"):
        calculate_accrued_interest(
            face_value=D("1000"),
            annual_coupon_rate=D("0.10"),
            previous_coupon_date=date(2025, 1, 1),
            settlement_date=date(2025, 7, 1),
            next_coupon_date=date(2025, 7, 1),
            convention=DayCountConvention.ACTUAL_360,
        )


@pytest.mark.parametrize(
    "face, rate, previous, settlement, next_coupon, message",
    [
        (D("0"), D("0.1"), date(2025, 1, 1), date(2025, 2, 1), date(2025, 7, 1), "Face value"),
        (D("100"), D("-0.1"), date(2025, 1, 1), date(2025, 2, 1), date(2025, 7, 1), "coupon rate"),
        (D("100"), D("0.1"), date(2025, 2, 1), date(2025, 1, 1), date(2025, 7, 1), "earlier"),
        (D("100"), D("0.1"), date(2025, 1, 1), date(2025, 8, 1), date(2025, 7, 1), "earlier"),
    ],
)
def test_accrued_interest_rejects_invalid_inputs(
    face, rate, previous, settlement, next_coupon, message
) -> None:
    with pytest.raises(CalculationInputError, match=message):
        calculate_accrued_interest(
            face_value=face,
            annual_coupon_rate=rate,
            previous_coupon_date=previous,
            settlement_date=settlement,
            next_coupon_date=next_coupon,
            convention=DayCountConvention.ACTUAL_360,
        )


def test_dirty_price_equals_clean_plus_accrued_interest() -> None:
    result = calculate_dirty_price(
        clean_price=D("98750.25"), accrued_interest=D("1250.75")
    )
    assert result.dirty_price == D("100001.00")


@pytest.mark.parametrize(
    "clean, accrued",
    [(D("-1"), D("0")), (D("100"), D("-1")), (D("NaN"), D("0"))],
)
def test_dirty_price_rejects_invalid_inputs(clean, accrued) -> None:
    with pytest.raises(CalculationInputError):
        calculate_dirty_price(clean_price=clean, accrued_interest=accrued)
