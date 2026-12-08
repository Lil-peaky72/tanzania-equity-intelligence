from datetime import date
from decimal import Decimal

import pytest

from app.domains.earnings_quality import (
    EarningsQualityPeriod,
    analyze_earnings_quality,
    compare_earnings_quality_periods,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal


def period(
    year: int,
    *,
    revenue: str = "1000",
    net_income: str = "120",
    operating_cash_flow: str = "150",
    opening_assets: str = "900",
    closing_assets: str = "1100",
    receivables: str | None = "100",
    inventory: str | None = "80",
) -> EarningsQualityPeriod:
    return EarningsQualityPeriod(
        period_start=date(year, 1, 1),
        period_end=date(year, 12, 31),
        duration_months=12,
        currency="TZS",
        source_reference=f"Audited annual report {year}",
        revenue=D(revenue),
        net_income=D(net_income),
        operating_cash_flow=D(operating_cash_flow),
        opening_total_assets=D(opening_assets),
        closing_total_assets=D(closing_assets),
        trade_receivables=D(receivables) if receivables is not None else None,
        inventory=D(inventory) if inventory is not None else None,
    )


def test_accrual_and_cash_conversion_indicators_reconcile() -> None:
    result = analyze_earnings_quality(period(2025))
    assert result.average_total_assets == D("1000")
    assert result.accruals == D("-30")
    assert result.accrual_ratio == D("-0.03")
    assert result.operating_cash_flow_to_net_income == D("1.25")
    assert result.operating_cash_flow_margin == D("0.15")
    assert result.source_reference == "Audited annual report 2025"


def test_zero_denominators_produce_unavailable_not_zero() -> None:
    result = analyze_earnings_quality(
        period(2025, revenue="0", net_income="0", opening_assets="0", closing_assets="0")
    )
    assert result.accrual_ratio is None
    assert result.operating_cash_flow_to_net_income is None
    assert result.operating_cash_flow_margin is None


def test_negative_net_income_keeps_signed_cash_conversion() -> None:
    result = analyze_earnings_quality(
        period(2025, net_income="-100", operating_cash_flow="-50")
    )
    assert result.operating_cash_flow_to_net_income == D("0.5")


def test_growth_divergence_is_calculated_from_explicit_periods() -> None:
    result = compare_earnings_quality_periods(
        prior=period(2024, revenue="1000", receivables="100", inventory="80"),
        current=period(2025, revenue="1100", receivables="140", inventory="100"),
    )
    assert result.revenue_growth == D("0.1")
    assert result.receivables_growth == D("0.4")
    assert result.inventory_growth == D("0.25")
    assert result.receivables_growth_minus_revenue_growth == D("0.3")
    assert result.inventory_growth_minus_revenue_growth == D("0.15")


def test_missing_and_zero_prior_working_capital_values_are_not_imputed() -> None:
    result = compare_earnings_quality_periods(
        prior=period(2024, revenue="0", receivables=None, inventory="0"),
        current=period(2025, revenue="100", receivables="50", inventory="10"),
    )
    assert result.revenue_growth is None
    assert result.receivables_growth is None
    assert result.inventory_growth is None
    assert result.receivables_growth_minus_revenue_growth is None


@pytest.mark.parametrize(
    "prior,current,message",
    [
        (period(2024), period(2025, revenue="1000"), "same currency"),
        (period(2024), EarningsQualityPeriod(
            period_start=date(2025, 1, 1),
            period_end=date(2025, 6, 30),
            duration_months=6,
            currency="TZS",
            source_reference="Interim report",
            revenue=D("500"),
            net_income=D("50"),
            operating_cash_flow=D("60"),
            opening_total_assets=D("900"),
            closing_total_assets=D("950"),
        ), "matching duration"),
    ],
)
def test_comparison_rejects_non_comparable_periods(prior, current, message) -> None:
    if message == "same currency":
        current = EarningsQualityPeriod(
            period_start=current.period_start,
            period_end=current.period_end,
            duration_months=current.duration_months,
            currency="USD",
            source_reference=current.source_reference,
            revenue=current.revenue,
            net_income=current.net_income,
            operating_cash_flow=current.operating_cash_flow,
            opening_total_assets=current.opening_total_assets,
            closing_total_assets=current.closing_total_assets,
        )
    with pytest.raises(CalculationInputError, match=message):
        compare_earnings_quality_periods(prior=prior, current=current)


def test_inputs_reject_non_finite_and_negative_working_capital_values() -> None:
    with pytest.raises(CalculationInputError):
        period(2025, revenue="NaN")
    with pytest.raises(CalculationInputError, match="cannot be negative"):
        period(2025, receivables="-1")
