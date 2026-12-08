"""Normalized market-data domain contracts and validation."""

from .models import EquityDailyBar, MarketDataSource, PriceAdjustmentBasis
from .validation import (
    MarketDataInputError,
    validate_bar_for_analytics,
    validate_source_for_analytics,
)

__all__ = [
    "EquityDailyBar",
    "MarketDataSource",
    "PriceAdjustmentBasis",
    "MarketDataInputError",
    "validate_bar_for_analytics",
    "validate_source_for_analytics",
]

from .fx_translation import FXQuote, FXTranslationResult, translate_currency

__all__ += ["FXQuote", "FXTranslationResult", "translate_currency"]
