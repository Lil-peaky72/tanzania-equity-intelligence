from datetime import date
from decimal import Decimal

import pytest

from app.domains.market_data.fx_translation import FXQuote, translate_currency
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal


def quote():
    return FXQuote(
        base_currency="USD",
        quote_currency="TZS",
        rate=D("2500"),
        as_of_date=date(2026, 12, 1),
        source_reference="central-bank-observation-123",
    )


def test_direct_translation_uses_quote_currency_per_base_currency():
    result = translate_currency(
        amount=D("100"), from_currency="USD", to_currency="TZS", quote=quote()
    )
    assert result.output_amount == D("250000")
    assert result.applied_rate == D("2500")
    assert result.quote_convention == "quote_currency_per_base_currency"
    assert result.source_reference == "central-bank-observation-123"


def test_inverse_translation_divides_by_direct_quote():
    result = translate_currency(
        amount=D("250000"), from_currency="TZS", to_currency="USD", quote=quote()
    )
    assert result.output_amount == D("100")
    assert result.applied_rate == D("1") / D("2500")
    assert result.quote_convention == "base_currency_per_quote_currency"


def test_identity_translation_does_not_change_amount():
    result = translate_currency(
        amount=D("-12.50"), from_currency="USD", to_currency="USD", quote=quote()
    )
    assert result.output_amount == D("-12.50")
    assert result.applied_rate == D("1")
    assert result.quote_convention == "identity"


def test_quote_rejects_invalid_currency_rate_and_missing_source():
    with pytest.raises(CalculationInputError):
        FXQuote("usd", "TZS", D("2500"), date(2026, 1, 1), "source")
    with pytest.raises(CalculationInputError):
        FXQuote("USD", "TZS", D("0"), date(2026, 1, 1), "source")
    with pytest.raises(CalculationInputError):
        FXQuote("USD", "TZS", D("2500"), date(2026, 1, 1), " ")


def test_translation_rejects_unrelated_currency_pair():
    with pytest.raises(CalculationInputError, match="do not match"):
        translate_currency(
            amount=D("10"), from_currency="EUR", to_currency="TZS", quote=quote()
        )


def test_translation_rejects_non_decimal_and_non_finite_amounts():
    with pytest.raises(CalculationInputError):
        translate_currency(
            amount=10, from_currency="USD", to_currency="TZS", quote=quote()
        )
    with pytest.raises(CalculationInputError):
        translate_currency(
            amount=D("NaN"), from_currency="USD", to_currency="TZS", quote=quote()
        )
