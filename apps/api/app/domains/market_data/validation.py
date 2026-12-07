"""Use-rights and provenance gates for normalized market observations."""

from app.domains.governance.evidence import SourceRightsStatus

from .models import EquityDailyBar, MarketDataSource


class MarketDataInputError(ValueError):
    """Raised when market data cannot safely enter an analytical workflow."""


def validate_source_for_analytics(source: MarketDataSource, *, use_case: str) -> None:
    """Preflight the registered source's rights before any provider is contacted."""
    requested_use = use_case.strip()
    if not requested_use:
        raise MarketDataInputError("An explicit market-data use case is required.")
    if source.rights_status is not SourceRightsStatus.PERMITTED:
        raise MarketDataInputError(
            "Market data source rights must be assessed and permitted before analytics."
        )
    if requested_use not in source.permitted_uses:
        raise MarketDataInputError(
            f"Source permission does not include the requested use case: {requested_use}."
        )


def validate_bar_for_analytics(
    bar: EquityDailyBar,
    source: MarketDataSource,
    *,
    use_case: str,
) -> None:
    """Require an exact source link and explicit permission for the intended use.

    This gate does not verify the truth of the source data. Source authenticity,
    completeness, corporate-action treatment, and independent reconciliation
    remain separate review responsibilities.
    """
    validate_source_for_analytics(source, use_case=use_case)
    if bar.source_id != source.id:
        raise MarketDataInputError("Market bar references a different registered source.")
