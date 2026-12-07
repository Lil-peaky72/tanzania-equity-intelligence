"""Fixed-income day-count and coupon-accrual calculations.

Amounts are expressed in the bond's currency. Rates are annual Decimal
fractions. Dates are calendar dates. Settlement may equal the previous coupon
date but must be earlier than the next coupon date. No coupon schedule or
market convention is inferred.
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from app.domains.quantitative_finance.cost_of_capital import (
    CalculationInputError,
    _finite_decimal,
)

METHOD_VERSION = "1.0.0"


class DayCountConvention(str, Enum):
    ACTUAL_360 = "ACT/360"
    ACTUAL_365_FIXED = "ACT/365F"
    ACTUAL_ACTUAL_ISDA = "ACT/ACT ISDA"
    THIRTY_360_US = "30/360 US"


@dataclass(frozen=True, slots=True)
class AccruedInterestResult:
    face_value: Decimal
    annual_coupon_rate: Decimal
    previous_coupon_date: date
    settlement_date: date
    next_coupon_date: date
    day_count_convention: DayCountConvention
    accrued_year_fraction: Decimal
    accrued_interest: Decimal
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class DirtyPriceResult:
    clean_price: Decimal
    accrued_interest: Decimal
    dirty_price: Decimal
    method_version: str = METHOD_VERSION


def year_fraction(
    start_date: date,
    end_date: date,
    convention: DayCountConvention,
) -> Decimal:
    """Return the year fraction over [start_date, end_date).

    ACT/ACT ISDA splits the interval by calendar year, using 365 or 366
    according to each calendar year's length. 30/360 US applies the
    NASD-style end-of-February and 31st-day adjustments.
    """
    _validate_dates(start_date, end_date)
    if not isinstance(convention, DayCountConvention):
        raise CalculationInputError("convention must be a DayCountConvention.")

    if start_date == end_date:
        return Decimal("0")

    actual_days = (end_date - start_date).days
    if convention is DayCountConvention.ACTUAL_360:
        return Decimal(actual_days) / Decimal("360")
    if convention is DayCountConvention.ACTUAL_365_FIXED:
        return Decimal(actual_days) / Decimal("365")
    if convention is DayCountConvention.ACTUAL_ACTUAL_ISDA:
        return _actual_actual_isda(start_date, end_date)
    if convention is DayCountConvention.THIRTY_360_US:
        return Decimal(_thirty_360_us_days(start_date, end_date)) / Decimal("360")
    raise CalculationInputError("Unsupported day-count convention.")


def calculate_accrued_interest(
    *,
    face_value: Decimal,
    annual_coupon_rate: Decimal,
    previous_coupon_date: date,
    settlement_date: date,
    next_coupon_date: date,
    convention: DayCountConvention,
) -> AccruedInterestResult:
    """Calculate coupon accrued from the previous coupon date to settlement.

    Accrued interest = face value × annual coupon rate × elapsed year fraction.
    This uses the explicitly selected day-count convention. It does not infer
    frequency, stub periods, ex-coupon dates, or business-day adjustments.
    """
    face = _finite_decimal("face_value", face_value)
    coupon_rate = _finite_decimal("annual_coupon_rate", annual_coupon_rate)

    _validate_dates(previous_coupon_date, settlement_date)
    _validate_dates(settlement_date, next_coupon_date)
    if settlement_date >= next_coupon_date:
        raise CalculationInputError(
            "Settlement date must be earlier than the next coupon date."
        )
    if face <= 0:
        raise CalculationInputError("Face value must be greater than zero.")
    if coupon_rate < 0:
        raise CalculationInputError("Annual coupon rate cannot be negative.")
    if not isinstance(convention, DayCountConvention):
        raise CalculationInputError("convention must be a DayCountConvention.")

    elapsed_fraction = year_fraction(
        previous_coupon_date, settlement_date, convention
    )
    accrued = face * coupon_rate * elapsed_fraction
    return AccruedInterestResult(
        face_value=face,
        annual_coupon_rate=coupon_rate,
        previous_coupon_date=previous_coupon_date,
        settlement_date=settlement_date,
        next_coupon_date=next_coupon_date,
        day_count_convention=convention,
        accrued_year_fraction=elapsed_fraction,
        accrued_interest=accrued,
    )


def calculate_dirty_price(
    *, clean_price: Decimal, accrued_interest: Decimal
) -> DirtyPriceResult:
    """Convert clean price to dirty (invoice) price without rounding."""
    clean = _finite_decimal("clean_price", clean_price)
    accrued = _finite_decimal("accrued_interest", accrued_interest)
    if clean < 0:
        raise CalculationInputError("Clean price cannot be negative.")
    if accrued < 0:
        raise CalculationInputError("Accrued interest cannot be negative.")
    return DirtyPriceResult(
        clean_price=clean,
        accrued_interest=accrued,
        dirty_price=clean + accrued,
    )


def _validate_dates(start_date: date, end_date: date) -> None:
    if (
        not isinstance(start_date, date)
        or isinstance(start_date, datetime)
        or not isinstance(end_date, date)
        or isinstance(end_date, datetime)
    ):
        raise CalculationInputError("Dates must be datetime.date values, not timestamps.")
    if end_date < start_date:
        raise CalculationInputError("End date cannot be earlier than start date.")


def _actual_actual_isda(start_date: date, end_date: date) -> Decimal:
    total = Decimal("0")
    cursor = start_date
    while cursor < end_date:
        segment_end = (
            end_date
            if cursor.year == end_date.year
            else date(cursor.year + 1, 1, 1)
        )
        denominator = Decimal("366" if _is_leap_year(cursor.year) else "365")
        total += Decimal((segment_end - cursor).days) / denominator
        cursor = segment_end
    return total


def _is_leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _is_last_day_of_february(value: date) -> bool:
    return value.month == 2 and value.day == (
        date(value.year, 3, 1) - date(value.year, 2, 1)
    ).days


def _thirty_360_us_days(start_date: date, end_date: date) -> int:
    day_start = start_date.day
    day_end = end_date.day

    if _is_last_day_of_february(start_date):
        day_start = 30
    if _is_last_day_of_february(end_date) and _is_last_day_of_february(start_date):
        day_end = 30
    if day_end == 31 and day_start >= 30:
        day_end = 30
    if day_start == 31:
        day_start = 30

    return (
        360 * (end_date.year - start_date.year)
        + 30 * (end_date.month - start_date.month)
        + day_end
        - day_start
    )
