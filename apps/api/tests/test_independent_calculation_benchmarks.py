"""Independent formula benchmarks for the financial calculation engines.

Expected values below are derived from the published equations in the tests,
not by calling a second TEI implementation. Decimal arithmetic is used so the
checks do not depend on binary floating-point tolerances.
"""
from datetime import date
from decimal import Decimal, localcontext

from app.domains.fixed_income.bond_pricing import (
    BondCashFlow,
    calculate_bond_price,
    solve_yield_to_maturity,
)
from app.domains.fixed_income.day_count import DayCountConvention
from app.domains.fixed_income.risk_measures import calculate_bond_risk_measures
from app.domains.quantitative_finance.cost_of_capital import (
    calculate_capm,
    calculate_wacc,
)
from app.domains.quantitative_finance.discounted_cash_flow import calculate_dcf
from app.domains.quantitative_finance.dividend_discount import (
    calculate_gordon_growth_ddm,
    calculate_multistage_ddm,
)
from app.domains.quantitative_finance.stress_testing import (
    StressScenarioType,
    calculate_portfolio_stress,
)

D = Decimal


def test_capm_against_hand_calculated_security_market_line():
    result = calculate_capm(
        risk_free_rate=D("0.1175"),
        beta=D("0.95"),
        equity_risk_premium=D("0.0678"),
    )
    # Ke = Rf + beta * ERP = 11.75% + 0.95 * 6.78%.
    assert result.cost_of_equity == D("0.181910")


def test_wacc_against_market_value_weighted_formula():
    result = calculate_wacc(
        market_value_of_equity=D("700"),
        market_value_of_debt=D("300"),
        cost_of_equity=D("0.18"),
        pre_tax_cost_of_debt=D("0.10"),
        corporate_tax_rate=D("0.30"),
    )
    # 70% * 18% + 30% * 10% * (1 - 30%) = 14.7%.
    assert result.equity_weight == D("0.7")
    assert result.debt_weight == D("0.3")
    assert result.after_tax_cost_of_debt == D("0.070")
    assert result.wacc == D("0.1470")


def test_dcf_against_independent_explicit_pv_and_terminal_value_equations():
    cash_flows = (D("100"), D("120"), D("140"))
    wacc = D("0.10")
    growth = D("0.03")
    with localcontext() as ctx:
        ctx.prec = 40
        pv_explicit = sum(
            (cash_flows[t - 1] / ((D("1") + wacc) ** t) for t in range(1, 4)),
            D("0"),
        )
        terminal_value = cash_flows[-1] * (D("1") + growth) / (wacc - growth)
        pv_terminal = terminal_value / ((D("1") + wacc) ** 3)
        expected_ev = pv_explicit + pv_terminal
        expected_equity = expected_ev - D("50") - D("5") + D("10")
        expected_per_share = expected_equity / D("10")

        result = calculate_dcf(
            forecast_free_cash_flows=cash_flows,
            wacc=wacc,
            terminal_growth_rate=growth,
            net_debt=D("50"),
            diluted_shares=D("10"),
            other_claims=D("5"),
            non_operating_assets=D("10"),
        )

        assert abs(result.present_value_of_forecast_cash_flows - pv_explicit) < D("1e-30")
        assert abs(result.terminal_value - terminal_value) < D("1e-30")
        assert abs(result.terminal_value_present_value - pv_terminal) < D("1e-30")
        assert abs(result.enterprise_value - expected_ev) < D("1e-30")
        assert abs(result.equity_value - expected_equity) < D("1e-30")
        assert abs(result.value_per_share - expected_per_share) < D("1e-30")


def test_gordon_growth_ddm_against_closed_form():
    result = calculate_gordon_growth_ddm(
        next_dividend_per_share=D("12"),
        cost_of_equity=D("0.16"),
        perpetual_growth_rate=D("0.04"),
    )
    # P0 = D1 / (Ke - g) = 12 / (0.16 - 0.04) = 100.
    assert result.value_per_share == D("100")


def test_multistage_ddm_against_explicit_dividend_pv_plus_terminal_pv():
    dividends = (D("5"), D("6"), D("7"))
    ke = D("0.12")
    growth = D("0.03")
    with localcontext() as ctx:
        ctx.prec = 40
        pv_dividends = sum(
            (dividends[t - 1] / ((D("1") + ke) ** t) for t in range(1, 4)),
            D("0"),
        )
        terminal_at_year_3 = D("7") * (D("1") + growth) / (ke - growth)
        pv_terminal = terminal_at_year_3 / ((D("1") + ke) ** 3)
        result = calculate_multistage_ddm(
            forecast_dividends_per_share=dividends,
            cost_of_equity=ke,
            terminal_growth_rate=growth,
        )
        assert abs(result.present_value_of_explicit_dividends - pv_dividends) < D("1e-30")
        assert abs(result.terminal_value - terminal_at_year_3) < D("1e-30")
        assert abs(result.terminal_value_present_value - pv_terminal) < D("1e-30")
        assert abs(result.value_per_share - (pv_dividends + pv_terminal)) < D("1e-30")


def test_one_year_bond_price_and_ytm_against_single_cash_flow_discounting():
    settlement = date(2025, 1, 1)
    payment = date(2026, 1, 1)
    flows = (BondCashFlow(payment_date=payment, amount=D("110")),)
    convention = DayCountConvention.ACTUAL_365_FIXED

    price = calculate_bond_price(
        settlement_date=settlement,
        cash_flows=flows,
        annual_effective_yield=D("0.10"),
        convention=convention,
    )
    # 365 actual days / 365 = one year; 110 / (1.10)^1 = 100.
    assert price.discounted_cash_flows[0].year_fraction == D("1")
    assert price.dirty_price == D("100")

    ytm = solve_yield_to_maturity(
        settlement_date=settlement,
        cash_flows=flows,
        dirty_price=D("100"),
        convention=convention,
        price_tolerance=D("1e-18"),
    )
    assert abs(ytm.annual_effective_yield - D("0.10")) < D("1e-18")
    assert abs(ytm.repriced_dirty_price - D("100")) <= D("1e-18")


def test_single_cash_flow_duration_convexity_and_dv01_against_closed_form():
    result = calculate_bond_risk_measures(
        settlement_date=date(2025, 1, 1),
        cash_flows=(BondCashFlow(payment_date=date(2026, 1, 1), amount=D("110")),),
        annual_effective_yield=D("0.10"),
        convention=DayCountConvention.ACTUAL_365_FIXED,
    )
    # A single cash flow one year away has Macaulay duration exactly one year.
    assert result.dirty_price == D("100")
    assert result.macaulay_duration == D("1")
    assert result.modified_duration == D("1") / D("1.1")
    assert result.convexity == D("2") / (D("1.1") ** 2)
    expected_dv01 = D("100") - D("110") / D("1.1001")
    assert abs(result.dv01 - expected_dv01) < D("1e-28")


def test_portfolio_stress_against_weighted_asset_shock_arithmetic():
    result = calculate_portfolio_stress(
        scenario_id="independent-check",
        scenario_name="Two asset benchmark",
        scenario_type=StressScenarioType.HYPOTHETICAL,
        portfolio_value=D("1000"),
        weights={"A": D("0.60"), "B": D("0.40")},
        asset_shocks={"A": D("-0.10"), "B": D("0.05")},
        assumption_notes="Synthetic independent arithmetic benchmark.",
    )
    # P&L = 1000 * (0.60 * -10% + 0.40 * 5%) = -40.
    assert result.total_profit_loss == D("-40.0000")
    assert result.stressed_portfolio_value == D("960.0000")
    assert result.portfolio_return == D("-0.0400")
