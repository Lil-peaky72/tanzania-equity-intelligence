"""Transparent trading-comparable multiples and peer benchmark calculations.

All monetary inputs must share a currency, reporting period and valuation date.
Multiples are calculated only when their denominator is positive; undefined
multiples are returned as None rather than presented as meaningful values.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from .cost_of_capital import CalculationInputError, _finite_decimal

METHOD_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class TradingMultiplesResult:
    market_capitalisation: Decimal
    enterprise_value: Decimal
    price_earnings: Decimal | None
    price_book: Decimal | None
    price_sales: Decimal | None
    enterprise_value_ebitda: Decimal | None
    enterprise_value_sales: Decimal | None
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class PeerMultipleSummary:
    observation_count: int
    median: Decimal
    minimum: Decimal
    maximum: Decimal
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class ImpliedSharePriceResult:
    selected_multiple: Decimal
    target_financial_metric: Decimal
    diluted_shares: Decimal
    implied_equity_value: Decimal
    implied_share_price: Decimal
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class AssetBasedValuationResult:
    net_asset_value: Decimal
    diluted_shares: Decimal
    net_asset_value_per_share: Decimal
    method_version: str = METHOD_VERSION


def calculate_trading_multiples(
    *,
    share_price: Decimal,
    diluted_shares: Decimal,
    net_debt: Decimal,
    revenue: Decimal,
    ebitda: Decimal,
    net_income: Decimal,
    book_equity: Decimal,
) -> TradingMultiplesResult:
    """Calculate common equity and enterprise trading multiples.

    Market capitalisation = share price * diluted shares.
    Enterprise value = market capitalisation + net debt, where net debt is
    interest-bearing debt less cash (negative values represent net cash).
    P/E, P/B and P/S use market capitalisation. EV/EBITDA and EV/Sales use EV.
    A multiple is None if its denominator is zero or negative. This is
    intentional: negative earnings, book equity or EBITDA should not be
    interpreted as an ordinary positive valuation multiple.
    """
    price = _finite_decimal("share_price", share_price)
    shares = _finite_decimal("diluted_shares", diluted_shares)
    debt = _finite_decimal("net_debt", net_debt)
    sales = _finite_decimal("revenue", revenue)
    operating_earnings = _finite_decimal("ebitda", ebitda)
    earnings = _finite_decimal("net_income", net_income)
    equity = _finite_decimal("book_equity", book_equity)

    if price < 0:
        raise CalculationInputError("Share price cannot be negative.")
    if shares <= 0:
        raise CalculationInputError("Diluted shares must be greater than zero.")

    market_cap = price * shares
    enterprise_value = market_cap + debt

    def multiple(numerator: Decimal, denominator: Decimal) -> Decimal | None:
        return numerator / denominator if denominator > 0 else None

    return TradingMultiplesResult(
        market_capitalisation=market_cap,
        enterprise_value=enterprise_value,
        price_earnings=multiple(market_cap, earnings),
        price_book=multiple(market_cap, equity),
        price_sales=multiple(market_cap, sales),
        enterprise_value_ebitda=multiple(enterprise_value, operating_earnings)
        if enterprise_value > 0 else None,
        enterprise_value_sales=multiple(enterprise_value, sales)
        if enterprise_value > 0 else None,
    )


def calculate_peer_median_multiple(
    peer_multiples: Sequence[Decimal | None],
) -> PeerMultipleSummary:
    """Summarise valid positive peer multiples using the median.

    None values are excluded, allowing callers to pass multiples that were
    undefined because a peer had non-positive earnings or another denominator.
    Zero, negative and non-finite supplied multiples are rejected rather than
    silently discarded. At least one valid peer is required.
    """
    if isinstance(peer_multiples, (str, bytes)) or not isinstance(peer_multiples, Sequence):
        raise CalculationInputError("peer_multiples must be a sequence.")
    values: list[Decimal] = []
    for index, value in enumerate(peer_multiples):
        if value is None:
            continue
        item = _finite_decimal(f"peer_multiples[{index}]", value)
        if item <= 0:
            raise CalculationInputError("Peer multiples must be greater than zero.")
        values.append(item)
    if not values:
        raise CalculationInputError("At least one positive peer multiple is required.")
    ordered = sorted(values)
    middle = len(ordered) // 2
    median = (
        ordered[middle]
        if len(ordered) % 2
        else (ordered[middle - 1] + ordered[middle]) / Decimal("2")
    )
    return PeerMultipleSummary(
        observation_count=len(ordered),
        median=median,
        minimum=ordered[0],
        maximum=ordered[-1],
    )


def calculate_implied_share_price(
    *,
    selected_multiple: Decimal,
    target_financial_metric: Decimal,
    diluted_shares: Decimal,
) -> ImpliedSharePriceResult:
    """Convert a selected positive equity multiple into an implied share price.

    The supplied financial metric must be an equity metric compatible with
    the selected multiple (for example, net income with P/E or book equity
    with P/B). Enterprise-value multiples require a separate EV-to-equity
    bridge and must not be passed to this function as if they were equity
    multiples.
    """
    multiple = _finite_decimal("selected_multiple", selected_multiple)
    metric = _finite_decimal("target_financial_metric", target_financial_metric)
    shares = _finite_decimal("diluted_shares", diluted_shares)
    if multiple <= 0:
        raise CalculationInputError("Selected multiple must be greater than zero.")
    if metric <= 0:
        raise CalculationInputError("Target financial metric must be greater than zero.")
    if shares <= 0:
        raise CalculationInputError("Diluted shares must be greater than zero.")
    implied_equity = multiple * metric
    return ImpliedSharePriceResult(
        selected_multiple=multiple,
        target_financial_metric=metric,
        diluted_shares=shares,
        implied_equity_value=implied_equity,
        implied_share_price=implied_equity / shares,
    )


def calculate_asset_based_valuation(
    *,
    total_assets: Decimal,
    total_liabilities: Decimal,
    preferred_claims: Decimal = Decimal("0"),
    non_controlling_interest: Decimal = Decimal("0"),
    diluted_shares: Decimal,
) -> AssetBasedValuationResult:
    """Calculate NAV-style equity value from explicitly supplied balance-sheet inputs."""
    assets = _finite_decimal("total_assets", total_assets)
    liabilities = _finite_decimal("total_liabilities", total_liabilities)
    preferred = _finite_decimal("preferred_claims", preferred_claims)
    nci = _finite_decimal("non_controlling_interest", non_controlling_interest)
    shares = _finite_decimal("diluted_shares", diluted_shares)

    if assets < 0:
        raise CalculationInputError("Total assets cannot be negative.")
    if liabilities < 0:
        raise CalculationInputError("Total liabilities cannot be negative.")
    if preferred < 0:
        raise CalculationInputError("Preferred claims cannot be negative.")
    if nci < 0:
        raise CalculationInputError("Non-controlling interest cannot be negative.")
    if shares <= 0:
        raise CalculationInputError("Diluted shares must be greater than zero.")

    net_asset_value = assets - liabilities - preferred - nci
    if net_asset_value < 0:
        raise CalculationInputError(
            "Net asset value cannot be negative. Verify assets, liabilities and claims."
        )
    return AssetBasedValuationResult(
        net_asset_value=net_asset_value,
        diluted_shares=shares,
        net_asset_value_per_share=net_asset_value / shares,
    )
