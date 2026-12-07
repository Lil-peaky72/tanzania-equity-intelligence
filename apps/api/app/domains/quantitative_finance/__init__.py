"""Deterministic quantitative finance calculations for TEI."""

from .discounted_cash_flow import DCFResult, calculate_dcf
from .dividend_discount import (
    DDMResult,
    calculate_gordon_growth_ddm,
    calculate_multistage_ddm,
)
from .valuation_analysis import (
    DCFScenario,
    DCFScenarioResult,
    DCFValuationSensitivity,
    DDMScenarioResult,
    DDMValuationSensitivity,
    GordonDDMScenario,
    MultistageDDMScenario,
    calculate_dcf_scenarios,
    calculate_dcf_sensitivity,
    calculate_ddm_scenarios,
    calculate_gordon_growth_ddm_sensitivity,
    calculate_multistage_ddm_sensitivity,
)
from .cost_of_capital import (
    CAPMResult,
    WACCResult,
    calculate_capm,
    calculate_wacc,
)
from .benchmark_performance import (
    BenchmarkPerformanceResult,
    calculate_benchmark_performance,
)
from .portfolio_analytics import (
    AnnualizedRiskResult,
    CovarianceAnalysis,
    PortfolioRiskResult,
    ReturnStatistics,
    annualize_risk_statistics,
    calculate_covariance_analysis,
    calculate_portfolio_risk,
    calculate_return_statistics,
)

__all__ = [
    "CAPMResult",
    "WACCResult",
    "calculate_capm",
    "calculate_wacc",
    "DCFResult",
    "calculate_dcf",
    "DDMResult",
    "calculate_gordon_growth_ddm",
    "calculate_multistage_ddm",
    "DCFScenario",
    "DCFScenarioResult",
    "DCFValuationSensitivity",
    "DDMScenarioResult",
    "DDMValuationSensitivity",
    "GordonDDMScenario",
    "MultistageDDMScenario",
    "calculate_dcf_scenarios",
    "calculate_dcf_sensitivity",
    "calculate_ddm_scenarios",
    "calculate_gordon_growth_ddm_sensitivity",
    "calculate_multistage_ddm_sensitivity",
    "BenchmarkPerformanceResult",
    "calculate_benchmark_performance",
    "AnnualizedRiskResult",
    "CovarianceAnalysis",
    "PortfolioRiskResult",
    "ReturnStatistics",
    "annualize_risk_statistics",
    "calculate_covariance_analysis",
    "calculate_portfolio_risk",
    "calculate_return_statistics",
]
