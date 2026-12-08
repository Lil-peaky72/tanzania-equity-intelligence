"""Explicit, sourced trading sessions with time-zone-aware boundaries."""

from collections.abc import Mapping
from datetime import date, datetime, time, timedelta, timezone
from enum import StrEnum
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, computed_field, field_validator, model_validator

from app.domains.governance.evidence import SourceVerificationStatus
from app.domains.governance.models import EvidenceModel, SourceReference
from app.domains.market_data.models import MarketDataSource
from app.domains.market_data.validation import (
    MarketDataInputError,
    validate_source_for_analytics,
)

UTC = timezone.utc


class CalendarDateRangeError(ValueError):
    """Raised when a requested calendar range is invalid."""


class CalendarCoverageError(ValueError):
    """Raised when a requested date falls outside known calendar coverage."""


class CalendarUnavailableError(ValueError):
    """Raised when a calendar required for a query is absent."""


class CalendarEligibilityError(ValueError):
    """Raised when an unverified or unlicensed calendar enters analytics."""


class CalendarBoundaryError(ValueError):
    """Raised when a local session boundary cannot map to one UTC instant."""


class CalendarLookupStatus(StrEnum):
    SESSION = "session"
    NON_TRADING_DAY = "non_trading_day"
    UNKNOWN_CALENDAR = "unknown_calendar"
    OUTSIDE_COVERAGE = "outside_coverage"


def _validate_timezone_name(value: str) -> str:
    try:
        ZoneInfo(value)
    except ZoneInfoNotFoundError as exc:
        raise ValueError("timezone_name must be a valid IANA timezone") from exc
    return value


def _validate_local_interval(start: time, end: time, name: str) -> None:
    if start.tzinfo is not None or end.tzinfo is not None:
        raise ValueError(f"{name} times must be local wall-clock times")
    if end <= start:
        raise ValueError(f"{name} end must be later than its start")


class SessionBreak(EvidenceModel):
    """A recurring scheduled break inside a regular or special session."""

    starts_at_local: time
    ends_at_local: time

    @model_validator(mode="after")
    def validate_times(self) -> "SessionBreak":
        _validate_local_interval(self.starts_at_local, self.ends_at_local, "Session break")
        return self


class TradingSessionRule(EvidenceModel):
    """A recurring local exchange session for one weekday (Monday is zero)."""

    weekday: Annotated[int, Field(ge=0, le=6)]
    open_time: time
    close_time: time
    breaks: tuple[SessionBreak, ...] = ()

    @model_validator(mode="after")
    def validate_session_times(self) -> "TradingSessionRule":
        if self.open_time.tzinfo is not None or self.close_time.tzinfo is not None:
            raise ValueError("Session rule times must be local wall-clock times")
        if self.close_time <= self.open_time:
            raise ValueError("close_time must be later than open_time")
        _validate_session_breaks(self.open_time, self.close_time, self.breaks)
        return self


class SessionInterruption(EvidenceModel):
    """A sourced, date-specific interruption to an otherwise explicit session."""

    session_date: date
    starts_at_local: time
    ends_at_local: time
    source_id: UUID
    source: SourceReference
    source_event_reference: Annotated[str, Field(min_length=1, max_length=300)]

    @model_validator(mode="after")
    def validate_times(self) -> "SessionInterruption":
        _validate_local_interval(
            self.starts_at_local,
            self.ends_at_local,
            "Session interruption",
        )
        return self


def _validate_session_breaks(
    open_time: time,
    close_time: time,
    breaks: tuple[SessionBreak, ...],
) -> None:
    intervals: list[tuple[time, time]] = []
    for session_break in breaks:
        start = session_break.starts_at_local
        end = session_break.ends_at_local
        if start <= open_time or end >= close_time:
            raise ValueError("Session breaks must fall strictly inside session boundaries")
        intervals.append((start, end))
    intervals.sort()
    if any(current[0] < previous[1] for previous, current in zip(intervals, intervals[1:])):
        raise ValueError("Session breaks must not overlap")


class SpecialSession(EvidenceModel):
    """An explicitly published exceptional session, including early closes."""

    session_date: date
    open_time: time
    close_time: time
    breaks: tuple[SessionBreak, ...] = ()
    source_id: UUID
    source: SourceReference
    source_event_reference: Annotated[str, Field(min_length=1, max_length=300)]

    @model_validator(mode="after")
    def validate_session_times(self) -> "SpecialSession":
        if self.open_time.tzinfo is not None or self.close_time.tzinfo is not None:
            raise ValueError("Special-session times must be local wall-clock times")
        if self.close_time <= self.open_time:
            raise ValueError("special session close_time must be later than open_time")
        _validate_session_breaks(self.open_time, self.close_time, self.breaks)
        return self


class CalendarSession(EvidenceModel):
    """A resolved session with source traceability and UTC boundaries."""

    calendar_code: str
    session_date: date
    timezone_name: str
    opens_at_local: time
    closes_at_local: time
    source_id: UUID
    source: SourceReference
    breaks: tuple[SessionBreak, ...] = ()
    interruptions: tuple[SessionInterruption, ...] = ()
    is_special: bool = False

    @field_validator("timezone_name")
    @classmethod
    def timezone_must_exist(cls, value: str) -> str:
        return _validate_timezone_name(value)

    @model_validator(mode="after")
    def validate_boundaries(self) -> "CalendarSession":
        open_at = _local_time_to_utc(self.session_date, self.opens_at_local, self.timezone_name)
        close_at = _local_time_to_utc(self.session_date, self.closes_at_local, self.timezone_name)
        if close_at <= open_at:
            raise CalendarBoundaryError("UTC close boundary must be later than UTC open boundary")
        _validate_session_intervals(
            self.session_date,
            self.timezone_name,
            self.opens_at_local,
            self.closes_at_local,
            self.breaks,
            self.interruptions,
        )
        return self

    @computed_field
    @property
    def opens_at_utc(self) -> datetime:
        return _local_time_to_utc(self.session_date, self.opens_at_local, self.timezone_name)

    @computed_field
    @property
    def closes_at_utc(self) -> datetime:
        return _local_time_to_utc(self.session_date, self.closes_at_local, self.timezone_name)

    @computed_field
    @property
    def breaks_utc(self) -> tuple[tuple[datetime, datetime], ...]:
        return tuple(
            (
                _local_time_to_utc(self.session_date, item.starts_at_local, self.timezone_name),
                _local_time_to_utc(self.session_date, item.ends_at_local, self.timezone_name),
            )
            for item in self.breaks
        )

    @computed_field
    @property
    def interruptions_utc(self) -> tuple[tuple[datetime, datetime], ...]:
        return tuple(
            (
                _local_time_to_utc(self.session_date, item.starts_at_local, self.timezone_name),
                _local_time_to_utc(self.session_date, item.ends_at_local, self.timezone_name),
            )
            for item in self.interruptions
        )


class CalendarLookupResult(EvidenceModel):
    """Distinguishes a known closed day from unknown or uncovered calendar data."""

    status: CalendarLookupStatus
    session: CalendarSession | None = None

    @model_validator(mode="after")
    def validate_result(self) -> "CalendarLookupResult":
        if (self.status is CalendarLookupStatus.SESSION) != (self.session is not None):
            raise ValueError("only a SESSION result may contain a session")
        return self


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
    interruptions: tuple[SessionInterruption, ...] = ()
    schedule_version: Annotated[str, Field(min_length=1, max_length=60)]
    source_description: Annotated[str, Field(min_length=1, max_length=500)]
    source_id: UUID
    source: SourceReference
    recorded_by: Annotated[str, Field(min_length=1, max_length=200)]
    recorded_at: datetime
    verification_status: SourceVerificationStatus = SourceVerificationStatus.PENDING
    verified_by: Annotated[str | None, Field(min_length=1, max_length=200)] = None
    verified_at: datetime | None = None
    verification_reason: Annotated[str | None, Field(max_length=1000)] = None

    @field_validator("timezone_name")
    @classmethod
    def timezone_must_exist(cls, value: str) -> str:
        return _validate_timezone_name(value)

    @field_validator("recorded_at", "verified_at")
    @classmethod
    def timestamps_must_be_timezone_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Calendar timestamps must include a timezone")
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
        if any(
            d < self.valid_from or d > self.valid_to
            for d in (*self.holidays, *self.exceptional_closures, *special_dates)
        ):
            raise ValueError("Calendar exceptions must fall within the calendar validity range")
        if any(
            item.session_date < self.valid_from or item.session_date > self.valid_to
            for item in self.interruptions
        ):
            raise ValueError("Session interruptions must fall within the calendar validity range")
        if any(
            item.session_date in self.exceptional_closures
            or (
                item.session_date in self.holidays
                and item.session_date not in special_dates
            )
            or (
                item.session_date not in special_dates
                and item.session_date.weekday() not in weekdays
            )
            for item in self.interruptions
        ):
            raise ValueError("Session interruptions must refer to an explicit trading session")
        if self.source.retrieved_at > self.recorded_at:
            raise ValueError("Calendar source cannot be retrieved after it was recorded")
        if any(item.source.retrieved_at > self.recorded_at for item in self.special_sessions):
            raise ValueError("Special-session source cannot be retrieved after it was recorded")
        if any(item.source.retrieved_at > self.recorded_at for item in self.interruptions):
            raise ValueError("Interruption source cannot be retrieved after it was recorded")
        self._validate_verification()
        return self

    def _validate_verification(self) -> None:
        verification_values_present = self.verified_by is not None and self.verified_at is not None
        if (self.verified_by is None) != (self.verified_at is None):
            raise ValueError("verified_by and verified_at must be supplied together")
        if self.verification_status is SourceVerificationStatus.PENDING:
            if verification_values_present or self.verification_reason is not None:
                raise ValueError("pending verification cannot include a verifier or reason")
            return
        if not verification_values_present:
            raise ValueError("verified or rejected calendars require verifier metadata")
        if self.verified_by == self.recorded_by:
            raise ValueError("calendar verifier must be independent from the recorder")
        if self.verified_at is not None and self.verified_at < self.recorded_at:
            raise ValueError("verified_at cannot precede recorded_at")
        if self.verification_status is SourceVerificationStatus.REJECTED:
            if not self.verification_reason:
                raise ValueError("rejected calendars require a verification_reason")
        elif self.verification_reason is not None:
            raise ValueError("verification_reason is only valid for rejected calendars")

    def session_for(self, session_date: date) -> CalendarSession | None:
        """Return a session inside coverage, or None for a known non-trading date."""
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
                source_id=special.source_id,
                source=special.source,
                breaks=special.breaks,
                interruptions=tuple(
                    item for item in self.interruptions if item.session_date == session_date
                ),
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
            source_id=self.source_id,
            source=self.source,
            breaks=rule.breaks,
            interruptions=tuple(
                item for item in self.interruptions if item.session_date == session_date
            ),
            is_special=False,
        )


def _local_time_to_utc(session_date: date, local_time: time, timezone_name: str) -> datetime:
    """Resolve a local time only when it maps unambiguously to one UTC instant."""
    zone = ZoneInfo(timezone_name)
    local_naive = datetime.combine(session_date, local_time)
    instants: set[datetime] = set()
    for fold in (0, 1):
        candidate = local_naive.replace(tzinfo=zone, fold=fold)
        instant = candidate.astimezone(UTC)
        if instant.astimezone(zone).replace(tzinfo=None) == local_naive:
            instants.add(instant)
    if not instants:
        raise CalendarBoundaryError("Local session boundary does not exist in this timezone")
    if len(instants) != 1:
        raise CalendarBoundaryError("Ambiguous local session boundary needs explicit resolution")
    return next(iter(instants))


def _validate_session_intervals(
    session_date: date,
    timezone_name: str,
    open_time: time,
    close_time: time,
    breaks: tuple[SessionBreak, ...],
    interruptions: tuple[SessionInterruption, ...],
) -> None:
    open_at = _local_time_to_utc(session_date, open_time, timezone_name)
    close_at = _local_time_to_utc(session_date, close_time, timezone_name)
    intervals: list[tuple[datetime, datetime]] = []
    for session_break in breaks:
        start = _local_time_to_utc(
            session_date,
            session_break.starts_at_local,
            timezone_name,
        )
        end = _local_time_to_utc(
            session_date,
            session_break.ends_at_local,
            timezone_name,
        )
        if start <= open_at or end >= close_at:
            raise CalendarBoundaryError("Session breaks must fall strictly inside session boundaries")
        intervals.append((start, end))
    for interruption in interruptions:
        if interruption.session_date != session_date:
            raise CalendarBoundaryError("Interruption date must match its resolved session")
        start = _local_time_to_utc(
            session_date,
            interruption.starts_at_local,
            timezone_name,
        )
        end = _local_time_to_utc(
            session_date,
            interruption.ends_at_local,
            timezone_name,
        )
        if start <= open_at or end >= close_at:
            raise CalendarBoundaryError("Session interruptions must fall inside session boundaries")
        intervals.append((start, end))
    intervals.sort()
    if any(current[0] < previous[1] for previous, current in zip(intervals, intervals[1:])):
        raise CalendarBoundaryError("Session breaks and interruptions must not overlap")


def lookup_trading_session(
    calendar: TradingCalendar | None,
    session_date: date,
) -> CalendarLookupResult:
    """Return explicit session, closed-day, unknown-calendar, or coverage state."""
    if calendar is None:
        return CalendarLookupResult(status=CalendarLookupStatus.UNKNOWN_CALENDAR)
    if session_date < calendar.valid_from or session_date > calendar.valid_to:
        return CalendarLookupResult(status=CalendarLookupStatus.OUTSIDE_COVERAGE)
    session = calendar.session_for(session_date)
    if session is None:
        return CalendarLookupResult(status=CalendarLookupStatus.NON_TRADING_DAY)
    return CalendarLookupResult(status=CalendarLookupStatus.SESSION, session=session)


def get_trading_session(calendar: TradingCalendar | None, session_date: date) -> CalendarSession | None:
    """Compatibility helper; use lookup_trading_session to distinguish unknown states."""
    return lookup_trading_session(calendar, session_date).session


def is_trading_day(calendar: TradingCalendar | None, session_date: date) -> bool | None:
    """Return None when calendar coverage is unknown; otherwise return the known result."""
    result = lookup_trading_session(calendar, session_date)
    if result.status in (
        CalendarLookupStatus.UNKNOWN_CALENDAR,
        CalendarLookupStatus.OUTSIDE_COVERAGE,
    ):
        return None
    return result.status is CalendarLookupStatus.SESSION


def trading_sessions_between(
    calendar: TradingCalendar | None,
    start_date: date,
    end_date: date,
) -> tuple[CalendarSession, ...]:
    """Return sessions in an inclusive, fully covered date range."""
    if end_date < start_date:
        raise CalendarDateRangeError("end_date must be on or after start_date")
    if calendar is None:
        raise CalendarUnavailableError("A calendar is required for a date-range query")
    if start_date < calendar.valid_from or end_date > calendar.valid_to:
        raise CalendarCoverageError("Requested range must be fully covered by the calendar")
    sessions: list[CalendarSession] = []
    current = start_date
    while current <= end_date:
        session = calendar.session_for(current)
        if session is not None:
            sessions.append(session)
        current += timedelta(days=1)
    return tuple(sessions)


def require_calendar_eligible(
    calendar: TradingCalendar,
    sources: Mapping[UUID, MarketDataSource],
    *,
    use_case: str,
    start_date: date | None = None,
    end_date: date | None = None,
) -> None:
    """Require independent schedule verification, coverage, and rights for analytics."""
    if calendar.verification_status is not SourceVerificationStatus.VERIFIED:
        raise CalendarEligibilityError("Calendar must be independently verified before analytics")
    if calendar.verified_by == calendar.recorded_by:
        raise CalendarEligibilityError("Calendar verifier must be independent from the recorder")
    if (start_date is None) != (end_date is None):
        raise CalendarDateRangeError("start_date and end_date must be supplied together")
    if start_date is not None and end_date is not None:
        if end_date < start_date:
            raise CalendarDateRangeError("end_date must be on or after start_date")
        if start_date < calendar.valid_from or end_date > calendar.valid_to:
            raise CalendarCoverageError("Requested range must be fully covered by the calendar")

    source_ids = {calendar.source_id}
    for special in calendar.special_sessions:
        if start_date is None or (
            end_date is not None and start_date <= special.session_date <= end_date
        ):
            source_ids.add(special.source_id)
    for interruption in calendar.interruptions:
        if start_date is None or (
            end_date is not None
            and start_date <= interruption.session_date <= end_date
        ):
            source_ids.add(interruption.source_id)
    for source_id in source_ids:
        source = sources.get(source_id)
        if source is None:
            raise CalendarEligibilityError(f"Calendar source {source_id} is not registered")
        try:
            validate_source_for_analytics(
                source,
                use_case=use_case,
                expected_source_id=source_id,
            )
        except MarketDataInputError as exc:
            raise CalendarEligibilityError(str(exc)) from exc
