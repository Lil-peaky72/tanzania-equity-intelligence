from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.trading_comparables import (
    calculate_asset_based_valuation,
    calculate_implied_share_price,
    calculate_peer_median_multiple,
    calculate_trading_multiples,
)

D = Decimal


def test_trading_multiples_calculate_equity_and_enterprise_values():
    result = calculate_trading_multiples(
        share_price=D("20"), diluted_shares=D("100"), net_debt=D("300"),
        revenue=D("500"), ebitda=D("100"), net_income=D("40"), book_equity=D("250"),
    )
    assert result.market_capitalisation == D("2000")
    assert result.enterprise_value == D("2300")
    assert result.price_earnings == D("50")
    assert result.price_book == D("8")
    assert result.price_sales == D("4")
    assert result.enterprise_value_ebitda == D("23")
    assert result.enterprise_value_sales == D("4.6")


def test_trading_multiples_net_cash_reduces_enterprise_value():
    result = calculate_trading_multiples(
        share_price=D("10"), diluted_shares=D("10"), net_debt=D("-25"),
        revenue=D("20"), ebitda=D("5"), net_income=D("2"), book_equity=D("10"),
    )
    assert result.enterprise_value == D("75")
    assert result.enterprise_value_ebitda == D("15")


def test_non_positive_denominators_produce_undefined_multiples():
    result = calculate_trading_multiples(
        share_price=D("10"), diluted_shares=D("10"), net_debt=D("0"),
        revenue=D("0"), ebitda=D("-2"), net_income=D("-1"), book_equity=D("0"),
    )
    assert result.price_earnings is None
    assert result.price_book is None
    assert result.price_sales is None
    assert result.enterprise_value_ebitda is None
    assert result.enterprise_value_sales is None


def test_peer_median_excludes_undefined_peers_and_handles_even_sample():
    result = calculate_peer_median_multiple((D("8"), None, D("10"), D("12")))
    assert result.observation_count == 3
    assert result.median == D("10")
    assert result.minimum == D("8")
    assert result.maximum == D("12")


def test_peer_median_rejects_empty_or_non_positive_observations():
    with pytest.raises(CalculationInputError, match="At least one"):
        calculate_peer_median_multiple((None, None))
    with pytest.raises(CalculationInputError, match="greater than zero"):
        calculate_peer_median_multiple((D("8"), D("0")))


def test_implied_share_price_from_equity_multiple():
    result = calculate_implied_share_price(
        selected_multiple=D("12"), target_financial_metric=D("50"),
        diluted_shares=D("100"),
    )
    assert result.implied_equity_value == D("600")
    assert result.implied_share_price == D("6")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"selected_multiple": D("0"), "target_financial_metric": D("50"), "diluted_shares": D("10")},
        {"selected_multiple": D("10"), "target_financial_metric": D("-1"), "diluted_shares": D("10")},
        {"selected_multiple": D("10"), "target_financial_metric": D("50"), "diluted_shares": D("0")},
    ],
)
def test_implied_share_price_rejects_invalid_inputs(kwargs):
    with pytest.raises(CalculationInputError):
        calculate_implied_share_price(**kwargs)


def test_trading_multiples_reject_invalid_share_inputs():
    with pytest.raises(CalculationInputError):
        calculate_trading_multiples(
            share_price=D("-1"), diluted_shares=D("10"), net_debt=D("0"),
            revenue=D("20"), ebitda=D("5"), net_income=D("2"), book_equity=D("10"),
        )


def test_asset_based_valuation_calculates_net_asset_value_per_share():
    result = calculate_asset_based_valuation(
        total_assets=D("1000"),
        total_liabilities=D("400"),
        preferred_claims=D("50"),
        non_controlling_interest=D("25"),
        diluted_shares=D("50"),
    )
    assert result.net_asset_value == D("525")
    assert result.net_asset_value_per_share == D("10.5")


def test_asset_based_valuation_preserves_negative_net_asset_value():
    result = calculate_asset_based_valuation(
        total_assets=D("100"),
        total_liabilities=D("150"),
        diluted_shares=D("10"),
    )
    assert result.net_asset_value == D("-50")
    assert result.net_asset_value_per_share == D("-5")
