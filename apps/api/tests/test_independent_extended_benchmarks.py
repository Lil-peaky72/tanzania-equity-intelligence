"""Independent formula benchmarks for additional TEI financial families."""
from datetime import date
from decimal import Decimal, localcontext

from app.domains.market_data.fx_translation import FXQuote, translate_currency
from app.domains.quantitative_finance.benchmark_performance import (
    calculate_benchmark_performance,
)
from app.domains.quantitative_finance.capital_budgeting import (
    calculate_mirr,
    calculate_npv,
)
from app.domains.quantitative_finance.equity_liquidity import (
    LiquidityObservation,
    calculate_equity_liquidity,
)
from app.domains.quantitative_finance.money_weighted_returns import (
    DatedCashFlow,
    calculate_money_weighted_return,
)
from app.domains.quantitative_finance.portfolio_analytics import (
    annualize_risk_statistics,
    calculate_covariance_analysis,
    calculate_portfolio_risk,
    calculate_return_statistics,
)
from app.domains.quantitative_finance.trading_comparables import (
    calculate_implied_share_price,
    calculate_peer_median_multiple,
    calculate_trading_multiples,
)

D = Decimal


def test_npv_against_period_zero_inclusive_discounting():
    cash_flows = (D("-100"), D("60"), D("60"))
    rate = D("0.10")
    with localcontext() as ctx:
        ctx.prec = 40
        expected = (
            D("-100")
            + D("60") / (D("1.10") ** 1)
            + D("60") / (D("1.10") ** 2)
        )
        result = calculate_npv(cash_flows, discount_rate=rate)
        assert abs(result.net_present_value - expected) < D("1e-27")


def test_mirr_against_separate_finance_and_reinvestment_equations():
    cash_flows = (D("-100"), D("60"), D("60"))
    finance_rate = D("0.10")
    reinvestment_rate = D("0.08")
    with localcontext() as ctx:
        ctx.prec = 40
        pv_outflows = D("100")
        fv_inflows = D("60") * D("1.08") + D("60")
        expected = (fv_inflows / pv_outflows).sqrt() - D("1")
        result = calculate_mirr(
            cash_flows,
            finance_rate=finance_rate,
            reinvestment_rate=reinvestment_rate,
        )
        assert result.present_value_of_negative_cash_flows == pv_outflows
        assert result.future_value_of_positive_cash_flows == fv_inflows
        assert abs(result.modified_internal_rate_of_return - expected) < D("1e-25")


def test_xirr_against_one_year_single_investment_and_terminal_proceeds():
    result = calculate_money_weighted_return((
        DatedCashFlow(date(2025, 1, 1), D("-100")),
        DatedCashFlow(date(2026, 1, 1), D("110")),
    ))
    # Actual days / 365 = 365 / 365 = one year; 110 / 100 - 1 = 10%.
    assert result.elapsed_days == 365
    assert abs(result.annualized_xirr - D("0.10")) < D("1e-25")
    assert abs(result.since_inception_return - D("0.10")) < D("1e-25")


def test_covariance_and_correlation_against_hand_calculated_sample_matrix():
    analysis = calculate_covariance_analysis((
        (D("0.10"), D("0.20"), D("0.30")),
        (D("0.20"), D("0.40"), D("0.60")),
    ))
    # Sample variances are 0.01 and 0.04; sample covariance is 0.02.
    assert analysis.observation_count == 3
    assert analysis.asset_means == (D("0.20"), D("0.40"))
    assert analysis.covariance_matrix == (
        (D("0.01"), D("0.02")),
        (D("0.02"), D("0.04")),
    )
    assert analysis.correlation_matrix[0][1] == D("1")
    assert analysis.correlation_matrix[1][0] == D("1")


def test_portfolio_risk_and_euler_contributions_against_two_asset_arithmetic():
    result = calculate_portfolio_risk(
        asset_returns=(
            (D("0.10"), D("0.20"), D("0.30")),
            (D("0.20"), D("0.40"), D("0.60")),
        ),
        weights=(D("0.60"), D("0.40")),
    )
    # E[Rp] = 0.6*0.2 + 0.4*0.4 = 0.28.
    # Variance = w'Σw = 0.0196; sigma = 0.14.
    assert result.expected_period_return == D("0.28")
    assert result.portfolio_variance == D("0.0196")
    assert result.portfolio_standard_deviation == D("0.14")
    assert result.component_risk_contributions == (D("0.06"), D("0.08"))
    assert sum(result.component_risk_contributions, D("0")) == result.portfolio_standard_deviation
    assert abs(sum(result.percentage_risk_contributions, D("0")) - D("1")) < D("1e-25")


def test_benchmark_beta_alpha_and_treynor_against_parallel_series():
    result = calculate_benchmark_performance(
        asset_returns=(D("0.15"), D("0.25"), D("0.35")),
        benchmark_returns=(D("0.10"), D("0.20"), D("0.30")),
        risk_free_rate_per_period=D("0.01"),
        periods_per_year=4,
    )
    # Asset = benchmark + 5% in every period: beta 1 and Jensen alpha 5%.
    assert result.beta == D("1")
    assert result.jensen_alpha_per_period == D("0.05")
    assert result.asset_arithmetic_mean == D("0.25")
    assert result.benchmark_arithmetic_mean == D("0.20")
    assert result.treynor_ratio_annualized == D("0.96")
    assert result.tracking_error_annualized == D("0")
    assert result.information_ratio_annualized is None


def test_trading_multiples_against_market_cap_and_enterprise_value_formulas():
    result = calculate_trading_multiples(
        share_price=D("10"),
        diluted_shares=D("100"),
        net_debt=D("100"),
        revenue=D("200"),
        ebitda=D("50"),
        net_income=D("20"),
        book_equity=D("80"),
    )
    # Market cap = 10*100 = 1,000; EV = 1,000+100 = 1,100.
    assert result.market_capitalisation == D("1000")
    assert result.enterprise_value == D("1100")
    assert result.price_earnings == D("50")
    assert result.price_book == D("12.5")
    assert result.price_sales == D("5")
    assert result.enterprise_value_ebitda == D("22")
    assert result.enterprise_value_sales == D("5.5")


def test_peer_median_and_implied_equity_share_price_against_closed_form():
    peer = calculate_peer_median_multiple((D("8"), D("10"), D("12")))
    assert peer.observation_count == 3
    assert peer.median == D("10")
    assert peer.minimum == D("8")
    assert peer.maximum == D("12")

    implied = calculate_implied_share_price(
        selected_multiple=D("12"),
        target_financial_metric=D("100"),
        diluted_shares=D("50"),
    )
    assert implied.implied_equity_value == D("1200")
    assert implied.implied_share_price == D("24")


def test_fx_direct_and_inverse_quotes_against_quote_convention():
    quote = FXQuote(
        base_currency="USD",
        quote_currency="TZS",
        rate=D("2500"),
        as_of_date=date(2026, 12, 8),
        source_reference="Synthetic benchmark quote",
    )
    direct = translate_currency(
        amount=D("100"), from_currency="USD", to_currency="TZS", quote=quote
    )
    inverse = translate_currency(
        amount=D("250000"), from_currency="TZS", to_currency="USD", quote=quote
    )
    assert direct.output_amount == D("250000")
    assert direct.applied_rate == D("2500")
    assert inverse.output_amount == D("100")
    assert inverse.applied_rate == D("1") / D("2500")
    assert direct.source_reference == quote.source_reference


def test_equity_liquidity_against_explicit_trading_day_arithmetic():
    result = calculate_equity_liquidity(
        observations=(
            LiquidityObservation(date(2026, 1, 5), D("0.01"), D("1000000"), D("100")),
            LiquidityObservation(date(2026, 1, 6), D("-0.02"), D("0"), D("0")),
            LiquidityObservation(date(2026, 1, 7), D("0.03"), D("3000000"), D("300")),
        ),
        shares_outstanding=D("10000"),
    )
    assert result.observation_count == 3
    assert result.trading_day_count == 2
    assert result.zero_trading_day_count == 1
    assert result.zero_trading_day_ratio == D("1") / D("3")
    assert result.total_traded_value == D("4000000")
    assert result.median_traded_value_on_trading_days == D("2000000")
    assert result.average_amihud_illiquidity_per_tzs_million == D("0.01")
    assert result.average_daily_turnover == D("0.04") / D("3")


def test_return_statistics_and_annualization_use_declared_denominators():
    stats = calculate_return_statistics(
        (D("0.10"), D("-0.10"), D("0.20")),
        target_return=D("0"),
    )
    # Mean = 0.20/3; sample variance = sum squared deviations / (3-1).
    with localcontext() as ctx:
        ctx.prec = 40
        mean = D("0.20") / D("3")
        variance = sum(((x - mean) ** 2 for x in (D("0.10"), D("-0.10"), D("0.20"))), D("0")) / D("2")
        assert abs(stats.arithmetic_mean - mean) < D("1e-27")
        assert abs(stats.sample_variance - variance) < D("1e-27")
        annualized = annualize_risk_statistics(
            arithmetic_mean=D("0.02"),
            standard_deviation=D("0.03"),
            periods_per_year=12,
        )
        assert annualized.annualized_arithmetic_return == D("0.24")
        assert annualized.annualized_volatility == D("0.03") * D("12").sqrt()
