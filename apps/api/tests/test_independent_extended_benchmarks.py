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
        assert abs(result.net_present_value - expected) < D("1e-24")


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


def test_common_size_and_accounting_equation_against_statement_totals():
    from app.domains.financial_statement_analysis import (
        BALANCE_SHEET,
        INCOME_STATEMENT,
        FinancialStatementPeriod,
        analyze_financial_statements,
    )

    period = FinancialStatementPeriod(
        period_start=date(2025, 1, 1),
        period_end=date(2025, 12, 31),
        duration_months=12,
        currency="TZS",
        source_reference="Synthetic annual statement",
        statements={
            INCOME_STATEMENT: {
                "revenue": D("1000"),
                "cost_of_sales": D("600"),
                "net_income": D("100"),
            },
            BALANCE_SHEET: {
                "total_assets": D("1000"),
                "total_liabilities": D("600"),
                "total_equity": D("400"),
            },
        },
    )
    result = analyze_financial_statements(period)
    proportions = {
        (line.statement_type, line.line_item): line.proportion
        for line in result.common_size
    }
    assert proportions[(INCOME_STATEMENT, "cost_of_sales")] == D("0.6")
    assert proportions[(INCOME_STATEMENT, "net_income")] == D("0.1")
    assert proportions[(BALANCE_SHEET, "total_equity")] == D("0.4")
    assert result.accounting_equation is not None
    assert result.accounting_equation.liabilities_plus_equity == D("1000")
    assert result.accounting_equation.difference == D("0")
    assert result.accounting_equation.balances is True


def test_earnings_quality_accrual_and_cash_conversion_ratios_against_reported_inputs():
    from app.domains.earnings_quality import (
        EarningsQualityPeriod,
        analyze_earnings_quality,
    )

    period = EarningsQualityPeriod(
        period_start=date(2025, 1, 1),
        period_end=date(2025, 12, 31),
        duration_months=12,
        currency="TZS",
        source_reference="Synthetic annual report",
        revenue=D("500"),
        net_income=D("120"),
        operating_cash_flow=D("100"),
        opening_total_assets=D("900"),
        closing_total_assets=D("1100"),
        trade_receivables=D("80"),
        inventory=D("50"),
    )
    result = analyze_earnings_quality(period)
    # Average assets = 1,000; accruals = NI - CFO = 20.
    assert result.average_total_assets == D("1000")
    assert result.accruals == D("20")
    assert result.accrual_ratio == D("0.02")
    assert result.operating_cash_flow_to_net_income == D("100") / D("120")
    assert result.operating_cash_flow_margin == D("0.2")


def test_descriptive_statistics_pearson_and_ols_against_exact_linear_sample():
    from app.domains.quantitative_finance.academic_statistics import (
        calculate_descriptive_statistics,
        calculate_pearson_correlation,
        calculate_simple_linear_regression,
    )

    stats = calculate_descriptive_statistics((D("1"), D("2"), D("3"), D("4")))
    assert stats.count == 4
    assert stats.mean == D("2.5")
    assert stats.median == D("2.5")
    assert stats.minimum == D("1")
    assert stats.maximum == D("4")
    assert stats.range == D("3")
    assert stats.population_variance == D("1.25")
    assert stats.sample_variance == D("5") / D("3")

    correlation = calculate_pearson_correlation(
        (D("1"), D("2"), D("3")),
        (D("2"), D("4"), D("6")),
    )
    assert correlation.observation_count == 3
    assert correlation.covariance == D("2")
    assert correlation.correlation_coefficient == D("1")

    regression = calculate_simple_linear_regression(
        (D("1"), D("2"), D("3")),
        (D("2"), D("4"), D("6")),
    )
    assert regression.intercept == D("0")
    assert regression.slope == D("2")
    assert regression.correlation_coefficient == D("1")
    assert regression.r_squared == D("1")
    assert regression.residual_sum_of_squares == D("0")
    assert regression.fitted_values == (D("2"), D("4"), D("6"))


def test_credit_spread_cs01_and_scenario_repricing_against_single_cash_flow():
    from app.domains.fixed_income.bond_pricing import BondCashFlow
    from app.domains.fixed_income.credit_spread_risk import (
        CreditSpreadScenario,
        calculate_credit_spread_risk,
    )
    from app.domains.fixed_income.day_count import DayCountConvention

    settlement = date(2025, 1, 1)
    flows = (BondCashFlow(payment_date=date(2026, 1, 1), amount=D("110")),)
    result = calculate_credit_spread_risk(
        settlement_date=settlement,
        cash_flows=flows,
        reference_yield=D("0.05"),
        credit_spread=D("0.05"),
        convention=DayCountConvention.ACTUAL_365_FIXED,
        scenarios=(CreditSpreadScenario(name="plus-100bp", spread_change=D("0.01")),),
    )
    base_price = D("110") / D("1.10")
    bumped_price = D("110") / D("1.1001")
    scenario_price = D("110") / D("1.11")
    assert result.base_yield == D("0.10")
    assert result.base_dirty_price == base_price
    assert abs(result.cs01 - (base_price - bumped_price)) < D("1e-25")
    assert abs(result.spread_duration - (base_price - bumped_price) / (base_price * D("0.0001"))) < D("1e-22")
    assert result.scenarios[0].stressed_yield == D("0.11")
    assert abs(result.scenarios[0].stressed_dirty_price - scenario_price) < D("1e-25")
    assert abs(result.scenarios[0].price_change - (scenario_price - base_price)) < D("1e-25")
