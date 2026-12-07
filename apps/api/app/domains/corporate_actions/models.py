"""Immutable, rights-aware corporate-action records."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import Field, field_validator, model_validator

from app.domains.governance.evidence import SourceVerificationStatus
from app.domains.governance.models import EvidenceModel, SourceReference
from app.domains.market_data.models import MarketDataSource
from app.domains.market_data.validation import (
    MarketDataInputError,
    validate_source_for_analytics,
)


class CorporateActionType(StrEnum):
    CASH_DIVIDEND = "cash_dividend"
    SPECIAL_DIVIDEND = "special_dividend"
    STOCK_SPLIT = "stock_split"
    SHARE_CONSOLIDATION = "share_consolidation"
    BONUS_ISSUE = "bonus_issue"
    RIGHTS_ISSUE = "rights_issue"
    OTHER = "other"


class CorporateActionStatus(StrEnum):
    ANNOUNCED = "announced"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class CorporateActionAnalyticsError(ValueError):
    """Raised when an action is not sufficiently verified for analytics."""


class CorporateAction(EvidenceModel):
    """A single sourced event with explicit dates, terms, and verification state."""

    id: UUID = Field(default_factory=uuid4)
    instrument_code: Annotated[str, Field(min_length=1, max_length=32)]
    action_type: CorporateActionType
    status: CorporateActionStatus
    announcement_date: date
    ex_date: date
    record_date: date | None = None
    payment_date: date | None = None
    currency_code: Annotated[str | None, Field(pattern=r"^[A-Z]{3}$")] = None
    cash_amount_per_share: Decimal | None = None
    new_shares: Decimal | None = None
    old_shares: Decimal | None = None
    subscription_price_per_share: Decimal | None = None
    other_action_description: Annotated[str | None, Field(min_length=1, max_length=300)] = None
    source_id: UUID
    source: SourceReference
    source_event_reference: Annotated[str, Field(min_length=1, max_length=300)]
    recorded_by: Annotated[str, Field(min_length=1, max_length=200)]
    recorded_at: datetime
    verification_status: SourceVerificationStatus = SourceVerificationStatus.PENDING
    verified_by: Annotated[str | None, Field(min_length=1, max_length=200)] = None
    verified_at: datetime | None = None
    verification_reason: Annotated[str | None, Field(max_length=1000)] = None
    cancellation_reason: Annotated[str | None, Field(max_length=1000)] = None
    notes: Annotated[str | None, Field(max_length=2000)] = None

    @field_validator("recorded_at", "verified_at")
    @classmethod
    def timestamps_must_be_timezone_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("Corporate-action timestamps must include a timezone")
        return value

    @field_validator("cash_amount_per_share", "subscription_price_per_share")
    @classmethod
    def cash_amounts_must_be_finite_and_non_negative(
        cls, value: Decimal | None
    ) -> Decimal | None:
        if value is not None and (not value.is_finite() or value < 0):
            raise ValueError("Corporate-action cash amounts must be finite and non-negative")
        return value

    @field_validator("new_shares", "old_shares")
    @classmethod
    def share_ratios_must_be_finite_and_positive(
        cls, value: Decimal | None
    ) -> Decimal | None:
        if value is not None and (not value.is_finite() or value <= 0):
            raise ValueError("Corporate-action share ratios must be finite and positive")
        return value

    @model_validator(mode="after")
    def validate_event(self) -> "CorporateAction":
        if self.announcement_date > self.ex_date:
            raise ValueError("announcement_date cannot follow ex_date")
        if self.record_date is not None and self.record_date < self.ex_date:
            raise ValueError("record_date cannot precede ex_date")
        if self.payment_date is not None:
            if self.record_date is None:
                raise ValueError("payment_date requires record_date")
            if self.payment_date < self.record_date:
                raise ValueError("payment_date cannot precede record_date")
        if self.source.retrieved_at > self.recorded_at:
            raise ValueError("Corporate-action source cannot be retrieved after it was recorded")
        self._validate_verification()
        if self.status is CorporateActionStatus.CANCELLED and not self.cancellation_reason:
            raise ValueError("cancelled actions require a cancellation_reason")
        if self.status is not CorporateActionStatus.CANCELLED and self.cancellation_reason is not None:
            raise ValueError("cancellation_reason is only valid for cancelled actions")

        dividend = self.action_type in (
            CorporateActionType.CASH_DIVIDEND,
            CorporateActionType.SPECIAL_DIVIDEND,
        )
        ratio_action = self.action_type in (
            CorporateActionType.STOCK_SPLIT,
            CorporateActionType.SHARE_CONSOLIDATION,
            CorporateActionType.BONUS_ISSUE,
            CorporateActionType.RIGHTS_ISSUE,
        )
        if dividend and (self.cash_amount_per_share is None or self.currency_code is None):
            raise ValueError("dividend actions require cash_amount_per_share and currency_code")
        if not dividend and self.cash_amount_per_share is not None:
            raise ValueError("cash_amount_per_share is only valid for dividend actions")
        if ratio_action and (self.new_shares is None or self.old_shares is None):
            raise ValueError("share-ratio actions require new_shares and old_shares")
        if self.new_shares is not None and self.old_shares is not None:
            if self.action_type in (
                CorporateActionType.STOCK_SPLIT,
                CorporateActionType.BONUS_ISSUE,
            ) and self.new_shares <= self.old_shares:
                raise ValueError("split and bonus share multipliers must exceed one")
            if (
                self.action_type is CorporateActionType.SHARE_CONSOLIDATION
                and self.new_shares >= self.old_shares
            ):
                raise ValueError("consolidation share multipliers must be below one")
        if not ratio_action and (self.new_shares is not None or self.old_shares is not None):
            raise ValueError(
                "share ratios are only valid for split, consolidation, bonus, or rights actions"
            )
        if self.action_type is CorporateActionType.RIGHTS_ISSUE:
            if self.subscription_price_per_share is None or self.currency_code is None:
                raise ValueError("rights issues require subscription_price_per_share and currency_code")
        elif self.subscription_price_per_share is not None:
            raise ValueError("subscription_price_per_share is only valid for rights issues")
        if self.currency_code is not None and not (
            dividend or self.action_type is CorporateActionType.RIGHTS_ISSUE
        ):
            raise ValueError("currency_code is only valid for cash or rights actions")
        if self.action_type is CorporateActionType.OTHER and not self.other_action_description:
            raise ValueError("other actions require an other_action_description")
        if self.action_type is not CorporateActionType.OTHER and self.other_action_description is not None:
            raise ValueError("other_action_description is only valid for other actions")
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
            raise ValueError("verified or rejected actions require verifier metadata")
        if self.verified_by == self.recorded_by:
            raise ValueError("action verifier must be independent from the recorder")
        if self.verified_at is not None and self.verified_at < self.recorded_at:
            raise ValueError("verified_at cannot precede recorded_at")
        if self.verification_status is SourceVerificationStatus.REJECTED:
            if not self.verification_reason:
                raise ValueError("rejected actions require a verification_reason")
        elif self.verification_reason is not None:
            raise ValueError("verification_reason is only valid for rejected actions")

    @property
    def is_verified_for_analytics(self) -> bool:
        return (
            self.status in (CorporateActionStatus.CONFIRMED, CorporateActionStatus.COMPLETED)
            and self.verification_status is SourceVerificationStatus.VERIFIED
            and self.verified_by is not None
            and self.verified_at is not None
            and self.verified_by != self.recorded_by
        )


def require_analytics_eligible(
    action: CorporateAction,
    source: MarketDataSource,
    *,
    use_case: str,
) -> None:
    """Fail closed unless event status, independent verification, and rights all pass."""
    if not action.is_verified_for_analytics:
        raise CorporateActionAnalyticsError(
            "Corporate action must be confirmed or completed and independently verified before analytics."
        )
    try:
        validate_source_for_analytics(
            source,
            use_case=use_case,
            expected_source_id=action.source_id,
        )
    except MarketDataInputError as exc:
        raise CorporateActionAnalyticsError(str(exc)) from exc
