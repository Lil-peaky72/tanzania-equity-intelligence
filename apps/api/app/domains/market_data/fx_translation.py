"""Deterministic FX translation using explicitly supplied, sourced quotes.

Quote convention: rate is units of quote_currency for one unit of
base_currency. This module performs no market-data retrieval, interpolation,
date selection, or accounting-policy decision.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domains.quantitative_finance.cost_of_capital import (
    CalculationInputError,
    _finite_decimal,
)

METHOD_VERSION = "1.0.0"


def _currency_code(name: str, value: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 3
        or not value.isalpha()
        or value.upper() != value
    ):
        raise CalculationInputError(
            f"{name} must be a three-letter uppercase currency code."
        )
    return value


@dataclass(frozen=True, slots=True)
class FXQuote:
    """A sourced FX quote expressed as quote currency per base currency."""

    base_currency: str
    quote_currency: str
    rate: Decimal
    as_of_date: date
    source_reference: str

    def __post_init__(self) -> None:
        base = _currency_code("base_currency", self.base_currency)
        quote = _currency_code("quote_currency", self.quote_currency)
        if base == quote:
            raise CalculationInputError("Base and quote currencies must differ.")
        rate = _finite_decimal("rate", self.rate)
        if rate <= 0:
            raise CalculationInputError("FX rate must be greater than zero.")
        if not isinstance(self.as_of_date, date):
            raise CalculationInputError("as_of_date must be a date.")
        if not isinstance(self.source_reference, str) or not self.source_reference.strip():
            raise CalculationInputError("source_reference must be non-empty.")
        object.__setattr__(self, "source_reference", self.source_reference.strip())


@dataclass(frozen=True, slots=True)
class FXTranslationResult:
    input_amount: Decimal
    input_currency: str
    output_amount: Decimal
    output_currency: str
    applied_rate: Decimal
    quote_convention: str
    quote_as_of_date: date
    source_reference: str
    method_version: str = METHOD_VERSION


def translate_currency(
    *,
    amount: Decimal,
    from_currency: str,
    to_currency: str,
    quote: FXQuote,
) -> FXTranslationResult:
    """Translate an amount with a direct or inverse explicitly supplied quote.

    For a direct quote (from=base, to=quote), multiply by the rate.
    For the inverse direction, divide by the rate. The quote date and source
    are returned so downstream reports can preserve provenance.
    """
    value = _finite_decimal("amount", amount)
    source = _currency_code("from_currency", from_currency)
    target = _currency_code("to_currency", to_currency)
    if not isinstance(quote, FXQuote):
        raise CalculationInputError("quote must be an FXQuote.")
    if source == target:
        if quote.base_currency != source and quote.quote_currency != source:
            raise CalculationInputError(
                "Identity conversion currency must match the supplied FX quote."
            )
        applied_rate = Decimal("1")
        converted = value
        convention = "identity"
    elif (source, target) == (quote.base_currency, quote.quote_currency):
        applied_rate = quote.rate
        converted = value * applied_rate
        convention = "quote_currency_per_base_currency"
    elif (source, target) == (quote.quote_currency, quote.base_currency):
        applied_rate = Decimal("1") / quote.rate
        converted = value * applied_rate
        convention = "base_currency_per_quote_currency"
    else:
        raise CalculationInputError(
            "Requested currencies do not match the supplied FX quote."
        )
    return FXTranslationResult(
        input_amount=value,
        input_currency=source,
        output_amount=converted,
        output_currency=target,
        applied_rate=applied_rate,
        quote_convention=convention,
        quote_as_of_date=quote.as_of_date,
        source_reference=quote.source_reference,
    )
