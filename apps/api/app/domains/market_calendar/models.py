"""Explicit, timezone-labelled trading sessions; unknown calendars fail closed."""

from datetime import date, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, field_validator, model_validator

from app.domains.governance.models import EvidenceModel


class CalendarDateRangeError(ValueError):
    """Raised when a requested calendar range is invalid."""


class TradingSessionRule(EvidenceModel):
    """A recurring local exchange session for one weekday (Monday is zero)."""

    weekday: Annotated[int, Field(ge=0, le=6)]
    open_time: time
    close_time: time

    @model_validator(mode="after")
    def validate_session_times(self) -> "TradingSessionRule":
        if self.open_time.tzinfo is not None or self.close_time.tzinfo is not None:
            raise ValueError("Session rule times must be local wall-clock times")
        if self.close_time <= self.open_time:
            raise ValueError("close_time must be later than open_time")
        return self


class SpecialSession(EvidenceModel):
    """An explicitly published exceptional session, including early closes."""

    session_date: date
    open_time: time
    close_time: time
    source_reference: Annotated[str, Field(min_length=1, max_length=300)]

    @model_validator(mode="after")
    def validate_session_times(self) -> "SpecialSession":
        if self.open_time.tzinfo is not None or self.close_time.tzinfo is not None:
            raise ValueError("Special-session times must be local wall-clock times")
        if self.close_time <= self.open_time:
            raise ValueError("special session close_time must be later than open_time")
        return self


class CalendarSession(EvidenceModel):
    """A resolved session on a local exchange date."""

    calendar_code: str
    session_date: date
    timezone_name: str
    opens_at_local: time
    closes_at_local: time
    is_special: bool = False


class TradingCalendar(EvidenceModel):
    """A versioned exchange schedule; absent dates are never presumed tradable."""

    calendar_code: Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9_.-]{1,39}$")]
    display_name: Annotated[str, Field(min_length=2, max_length=160)]
    timezone_name: Annotated[str, Field(min_length=1, max_length=80)]
    valid_from: date
    valid_to: date
    regular_sessions: tuple[TradingSessionRule, ...]
    holidays: tuple[date, ...] = ()
    exceptional_closures: tuple[date, ...] = ()
    special_sessions: tuple[SpecialSession, ...] = ()
    schedule_version: Annotated[str, Field(min_length=1, max_length=60)]
    source_description: Annotated[str, Field(min_length=1, max_length=500)]

    @field_validator("timezone_name")
    @classmethod
    def timezone_must_exist(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("timezone_name must be a valid IANA timezone") from exc
        return value

    @model_validator(mode="after")
    def validate_schedule(self) -> "TradingCalendar":
        if self.valid_to < self.valid_from:
            raise ValueError("valid_to must be on or after valid_from")
        weekdays = [rule.weekday for rule in self.regular_sessions]
        if len(weekdays) != len(set(weekdays)):
            raise ValueError("Only one regular session rule is allowed per weekday")
        if len(self.holidays) != len(set(self.holidays)):
            raise ValueError("holidays must not contain duplicate dates")
        if len(self.exceptional_closures) != len(set(self.exceptional_closures)):
            raise ValueError("exceptional_closures must not contain duplicate dates")
        special_dates = [item.session_date for item in self.special_sessions]
        if len(special_dates) != len(set(special_dates)):
            raise ValueError("Only one special session is allowed per date")
        if set(special_dates) & set(self.exceptional_closures):
            raise ValueError("A date cannot be both a special session and an exceptional closure")
        if any(d < self.valid_from or d > self.valid_to for d in (*self.holidays, *self.exceptional_closures, *special_dates)):
            raise ValueError("Calendar exceptions must fall within the calendar validity range")
        return self

    def session_for(self, session_date: date) -> CalendarSession | None:
        """Return a known session, or None for closed/out-of-range/unknown dates."""
        if session_date < self.valid_from or session_date > self.valid_to:
            return None
        if session_date in self.exceptional_closures:
            return None
        special = next((item for item in self.special_sessions if item.session_date == session_date), None)
        if special is not None:
            return CalendarSession(
                calendar_code=self.calendar_code,
                session_date=session_date,
                timezone_name=self.timezone_name,
                opens_at_local=special.open_time,
                closes_at_local=special.close_time,
                is_special=True,
            )
        if session_date in self.holidays:
            return None
        rule = next((item for item in self.regular_sessions if item.weekday == session_date.weekday()), None)
        if rule is None:
            return None
        return CalendarSession(
            calendar_code=self.calendar_code,
            session_date=session_date,
            timezone_name=self.timezone_name,
            opens_at_local=rule.open_time,
            closes_at_local=rule.close_time,
            is_special=False,
        )


def get_trading_session(calendar: TradingCalendar | None, session_date: date) -> CalendarSession | None:
    """Resolve a session; a missing calendar deliberately returns no session."""
    return None if calendar is None else calendar.session_for(session_date)


def is_trading_day(calendar: TradingCalendar | None, session_date: date) -> bool:
    return get_trading_session(calendar, session_date) is not None


def trading_sessions_between(
    calendar: TradingCalendar | None,
    start_date: date,
    end_date: date,
) -> tuple[CalendarSession, ...]:
    """Return sessions in an inclusive date range; never infer missing calendars."""
    if end_date < start_date:
        raise CalendarDateRangeError("end_date must be on or after start_date")
    if calendar is None:
        return ()
    sessions: list[CalendarSession] = []
    current = start_date
    while current <= end_date:
        session = calendar.session_for(current)
        if session is not None:
            sessions.append(session)
        current += timedelta(days=1)
    return tuple(sessions)
