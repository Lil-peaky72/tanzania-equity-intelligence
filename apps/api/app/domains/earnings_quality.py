"""Transparent earnings-quality indicators from explicitly reported inputs.

These indicators highlight relationships between accounting earnings, cash
generation and working-capital growth. They are not fraud-detection scores,
audit opinions, credit ratings or investment recommendations.
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Mapping

from app.domains.quantitative_finance.cost_of_capital import (
    CalculationInputError,
    _finite_decimal,
)

METHOD_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class EarningsQualityPeriod:
    """Reported inputs for one issuer period; amounts share one currency."""

    period_start: date
    period_end: date
    duration_months: int
    currency: str
    source_reference: str
    revenue: Decimal
    net_income: Decimal
    operating_cash_flow: Decimal
    opening_total_assets: Decimal
    closing_total_assets: Decimal
    trade_receivables: Decimal | None = None
    inventory: Decimal | None = None

    def __post_init__(self) -> None:
        for field_name in ("period_start", "period_end"):
            value = getattr(self, field_name)
            if not isinstance(value, date) or isinstance(value, datetime):
                raise CalculationInputError(f"{field_name} must be a calendar date.")
        if self.period_start > self.period_end:
            raise CalculationInputError("period_start must not be after period_end.")
        if (
            not isinstance(self.duration_months, int)
            or isinstance(self.duration_months, bool)
            or not 1 <= self.duration_months <= 24
        ):
            raise CalculationInputError("duration_months must be an integer from 1 to 24.")
        if (
            not isinstance(self.currency, str)
            or len(self.currency) != 3
            or not self.currency.isalpha()
            or self.currency.upper() != self.currency
        ):
            raise CalculationInputError("currency must be a three-letter uppercase code.")
        if not isinstance(self.source_reference, str) or not self.source_reference.strip():
            raise CalculationInputError("source_reference must be non-empty.")

        for field_name in (
            "revenue",
            "net_income",
            "operating_cash_flow",
            "opening_total_assets",
            "closing_total_assets",
        ):
            _finite_decimal(field_name, getattr(self, field_name))
        for field_name in ("trade_receivables", "inventory"):
            value = getattr(self, field_name)
            if value is not None:
                _finite_decimal(field_name, value)
                if value < 0:
                    raise CalculationInputError(f"{field_name} cannot be negative.")
        if self.opening_total_assets < 0 or self.closing_total_assets < 0:
            raise CalculationInputError("Total assets cannot be negative.")


@dataclass(frozen=True, slots=True)
class EarningsQualityIndicators:
    period_start: date
    period_end: date
    currency: str
    source_reference: str
    average_total_assets: Decimal
    accruals: Decimal
    accrual_ratio: Decimal | None
    operating_cash_flow_to_net_income: Decimal | None
    operating_cash_flow_margin: Decimal | None
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class EarningsQualityTrend:
    prior_period_end: date
    current_period_end: date
    revenue_growth: Decimal | None
    receivables_growth: Decimal | None
    inventory_growth: Decimal | None
    receivables_growth_minus_revenue_growth: Decimal | None
    inventory_growth_minus_revenue_growth: Decimal | None
    prior_source_reference: str
    current_source_reference: str
    method_version: str = METHOD_VERSION


def analyze_earnings_quality(
    period: EarningsQualityPeriod,
) -> EarningsQualityIndicators:
    """Calculate accrual and cash-conversion indicators without imputations."""
    if not isinstance(period, EarningsQualityPeriod):
        raise CalculationInputError("period must be an EarningsQualityPeriod.")

    average_assets = (
        period.opening_total_assets + period.closing_total_assets
    ) / Decimal("2")
    accruals = period.net_income - period.operating_cash_flow
    accrual_ratio = (
        accruals / average_assets if average_assets != 0 else None
    )
    cash_conversion = (
        period.operating_cash_flow / period.net_income
        if period.net_income != 0
        else None
    )
    cash_margin = (
        period.operating_cash_flow / period.revenue
        if period.revenue != 0
        else None
    )

    return EarningsQualityIndicators(
        period_start=period.period_start,
        period_end=period.period_end,
        currency=period.currency,
        source_reference=period.source_reference.strip(),
        average_total_assets=average_assets,
        accruals=accruals,
        accrual_ratio=accrual_ratio,
        operating_cash_flow_to_net_income=cash_conversion,
        operating_cash_flow_margin=cash_margin,
    )


def compare_earnings_quality_periods(
    *,
    prior: EarningsQualityPeriod,
    current: EarningsQualityPeriod,
) -> EarningsQualityTrend:
    """Compare revenue and working-capital growth for comparable periods.

    Growth is unavailable when a required value is missing or the prior value
    is zero. Positive growth divergence is a review signal, not proof of
    deteriorating quality or manipulation.
    """
    if not isinstance(prior, EarningsQualityPeriod) or not isinstance(
        current, EarningsQualityPeriod
    ):
        raise CalculationInputError(
            "prior and current must be EarningsQualityPeriod values."
        )
    if prior.period_end >= current.period_end:
        raise CalculationInputError("prior period must end before current period.")
    if prior.currency != current.currency:
        raise CalculationInputError("Periods must use the same currency.")
    if prior.duration_months != current.duration_months:
        raise CalculationInputError("Periods must have matching duration_months.")

    revenue_growth = _growth(prior.revenue, current.revenue)
    receivables_growth = _optional_growth(
        prior.trade_receivables, current.trade_receivables
    )
    inventory_growth = _optional_growth(prior.inventory, current.inventory)

    return EarningsQualityTrend(
        prior_period_end=prior.period_end,
        current_period_end=current.period_end,
        revenue_growth=revenue_growth,
        receivables_growth=receivables_growth,
        inventory_growth=inventory_growth,
        receivables_growth_minus_revenue_growth=(
            receivables_growth - revenue_growth
            if receivables_growth is not None and revenue_growth is not None
            else None
        ),
        inventory_growth_minus_revenue_growth=(
            inventory_growth - revenue_growth
            if inventory_growth is not None and revenue_growth is not None
            else None
        ),
        prior_source_reference=prior.source_reference.strip(),
        current_source_reference=current.source_reference.strip(),
    )


def _growth(prior: Decimal, current: Decimal) -> Decimal | None:
    if prior == 0:
        return None
    return (current - prior) / abs(prior)


def _optional_growth(
    prior: Decimal | None, current: Decimal | None
) -> Decimal | None:
    if prior is None or current is None:
        return None
    return _growth(prior, current)
