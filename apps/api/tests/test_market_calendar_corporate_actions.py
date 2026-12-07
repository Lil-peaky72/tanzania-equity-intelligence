from datetime import date, datetime, time, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.domains.corporate_actions import (
    CorporateAction,
    CorporateActionAnalyticsError,
    CorporateActionStatus,
    CorporateActionType,
    require_analytics_eligible,
)
from app.domains.governance.models import SourceReference
from app.domains.market_calendar import (
    CalendarDateRangeError,
    SpecialSession,
    TradingCalendar,
    TradingSessionRule,
    get_trading_session,
    is_trading_day,
    trading_sessions_between,
)

NOW = datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)


def make_calendar(**changes):
    values = {
        "calendar_code": "DSE",
        "display_name": "Dar es Salaam Stock Exchange",
        "timezone_name": "Africa/Dar_es_Salaam",
        "valid_from": date(2026, 1, 1),
        "valid_to": date(2026, 12, 31),
        "regular_sessions": (
            TradingSessionRule(weekday=0, open_time=time(10), close_time=time(16)),
            TradingSessionRule(weekday=1, open_time=time(10), close_time=time(16)),
            TradingSessionRule(weekday=2, open_time=time(10), close_time=time(16)),
            TradingSessionRule(weekday=3, open_time=time(10), close_time=time(16)),
            TradingSessionRule(weekday=4, open_time=time(10), close_time=time(16)),
        ),
        "holidays": (date(2026, 12, 9),),
        "schedule_version": "test-v1",
        "source_description": "Test schedule fixture; not an official DSE calendar.",
    }
    values.update(changes)
    return TradingCalendar(**values)


def test_regular_session_and_timezone_are_explicit():
    calendar = make_calendar()
    session = get_trading_session(calendar, date(2026, 12, 7))

    assert session is not None
    assert session.calendar_code == "DSE"
    assert session.timezone_name == "Africa/Dar_es_Salaam"
    assert session.opens_at_local == time(10)
    assert session.closes_at_local == time(16)
    assert session.is_special is False


def test_weekends_holidays_and_out_of_range_are_not_sessions():
    calendar = make_calendar()

    assert not is_trading_day(calendar, date(2026, 12, 12))
    assert not is_trading_day(calendar, date(2026, 12, 9))
    assert not is_trading_day(calendar, date(2027, 1, 1))


def test_missing_calendar_fails_closed():
    assert get_trading_session(None, date(2026, 12, 7)) is None
    assert not is_trading_day(None, date(2026, 12, 7))
    assert trading_sessions_between(None, date(2026, 12, 7), date(2026, 12, 11)) == ()


def test_special_session_overrides_regular_schedule_and_supports_early_close():
    special = SpecialSession(
        session_date=date(2026, 12, 12),
        open_time=time(10),
        close_time=time(13),
        source_reference="official-notice-123",
    )
    calendar = make_calendar(special_sessions=(special,))
    session = calendar.session_for(date(2026, 12, 12))

    assert session is not None
    assert session.is_special
    assert session.closes_at_local == time(13)


def test_exceptional_closure_overrides_regular_weekday():
    calendar = make_calendar(exceptional_closures=(date(2026, 12, 8),))
    assert calendar.session_for(date(2026, 12, 8)) is None


def test_sessions_between_are_inclusive_and_ordered():
    calendar = make_calendar()
    sessions = trading_sessions_between(calendar, date(2026, 12, 7), date(2026, 12, 11))

    assert [item.session_date for item in sessions] == [
        date(2026, 12, 7),
        date(2026, 12, 8),
        date(2026, 12, 10),
        date(2026, 12, 11),
    ]


def test_invalid_calendar_ranges_and_duplicate_weekday_rules_are_rejected():
    with pytest.raises(ValidationError, match="valid_to"):
        make_calendar(valid_from=date(2026, 12, 31), valid_to=date(2026, 1, 1))
    with pytest.raises(ValidationError, match="one regular session"):
        make_calendar(regular_sessions=(
            TradingSessionRule(weekday=0, open_time=time(9), close_time=time(12)),
            TradingSessionRule(weekday=0, open_time=time(13), close_time=time(16)),
        ))


def test_invalid_timezone_and_conflicting_exceptions_are_rejected():
    with pytest.raises(ValidationError, match="IANA timezone"):
        make_calendar(timezone_name="Not/A_Timezone")
    with pytest.raises(ValidationError, match="both a special session"):
        make_calendar(
            exceptional_closures=(date(2026, 12, 12),),
            special_sessions=(SpecialSession(
                session_date=date(2026, 12, 12),
                open_time=time(10),
                close_time=time(13),
                source_reference="notice",
            ),),
        )


def make_source():
    return SourceReference(
        source_name="Issuer announcement",
        source_url="https://example.org/announcement",
        publication_date=date(2026, 12, 1),
        retrieved_at=NOW,
        locator="page 1, corporate action notice",
        document_sha256="a" * 64,
    )


def make_action(**changes):
    values = {
        "instrument_code": "TBL",
        "action_type": CorporateActionType.CASH_DIVIDEND,
        "status": CorporateActionStatus.CONFIRMED,
        "announcement_date": date(2026, 12, 1),
        "ex_date": date(2026, 12, 10),
        "record_date": date(2026, 12, 11),
        "payment_date": date(2026, 12, 20),
        "currency_code": "TZS",
        "cash_amount_per_share": Decimal("150"),
        "source": make_source(),
        "source_event_reference": "issuer-notice/2026/dividend",
        "recorded_by": "analyst-1",
        "recorded_at": NOW,
        "verified_by": "reviewer-2",
        "verified_at": NOW,
    }
    values.update(changes)
    return CorporateAction(**values)


def test_verified_confirmed_dividend_is_eligible():
    action = make_action()
    assert action.is_verified_for_analytics
    require_analytics_eligible(action)


@pytest.mark.parametrize(
    "changes",
    [
        {"status": CorporateActionStatus.ANNOUNCED, "verified_by": None, "verified_at": None},
        {"status": CorporateActionStatus.CANCELLED, "cancellation_reason": "Issuer cancelled"},
        {"verified_by": None, "verified_at": None},
    ],
)
def test_announced_cancelled_or_unverified_actions_are_blocked(changes):
    action = make_action(**changes)
    with pytest.raises(CorporateActionAnalyticsError):
        require_analytics_eligible(action)


def test_dividend_requires_amount_and_currency():
    with pytest.raises(ValidationError, match="cash_amount_per_share"):
        make_action(cash_amount_per_share=None)
    with pytest.raises(ValidationError, match="currency_code"):
        make_action(currency_code=None)


def test_split_requires_positive_share_ratio():
    split = make_action(
        action_type=CorporateActionType.STOCK_SPLIT,
        currency_code=None,
        cash_amount_per_share=None,
        new_shares=Decimal("2"),
        old_shares=Decimal("1"),
    )
    assert split.new_shares / split.old_shares == Decimal("2")
    with pytest.raises(ValidationError, match="share-ratio actions"):
        make_action(
            action_type=CorporateActionType.STOCK_SPLIT,
            currency_code=None,
            cash_amount_per_share=None,
        )


def test_rights_issue_requires_subscription_price_currency_and_ratio():
    rights = make_action(
        action_type=CorporateActionType.RIGHTS_ISSUE,
        cash_amount_per_share=None,
        new_shares=Decimal("1"),
        old_shares=Decimal("5"),
        subscription_price_per_share=Decimal("800"),
    )
    assert rights.subscription_price_per_share == Decimal("800")
    with pytest.raises(ValidationError, match="subscription_price_per_share"):
        make_action(
            action_type=CorporateActionType.RIGHTS_ISSUE,
            cash_amount_per_share=None,
            new_shares=Decimal("1"),
            old_shares=Decimal("5"),
            subscription_price_per_share=None,
        )


@pytest.mark.parametrize(
    "changes",
    [
        {"announcement_date": date(2026, 12, 11)},
        {"record_date": date(2026, 12, 9)},
        {"payment_date": date(2026, 12, 10)},
        {"cash_amount_per_share": Decimal("NaN")},
        {"cash_amount_per_share": Decimal("-1")},
        {"verified_at": datetime(2026, 12, 7, 10)},
    ],
)
def test_invalid_dates_amounts_and_timestamps_are_rejected(changes):
    with pytest.raises(ValidationError):
        make_action(**changes)


def test_cancellation_requires_reason():
    with pytest.raises(ValidationError, match="cancellation_reason"):
        make_action(status=CorporateActionStatus.CANCELLED)
