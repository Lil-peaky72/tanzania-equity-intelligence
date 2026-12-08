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
from .beta_estimation import BetaEstimationResult, estimate_thin_trading_beta
from .valuation_provenance import ValuationProvenance, create_valuation_provenance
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
    "ValuationProvenance",
    "create_valuation_provenance",
    "BetaEstimationResult",
    "estimate_thin_trading_beta",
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

from .portfolio_covariance import (
    CorrelationMatrixResult,
    CovarianceAlignment,
    CovarianceMatrixResult,
    calculate_correlation_matrix,
    calculate_covariance_matrix,
    covariance_matrix_from_values,
)
from .portfolio_optimization import (
    EfficientFrontierResult,
    MinimumVariancePortfolioResult,
    calculate_efficient_frontier,
    calculate_global_minimum_variance_portfolio,
    calculate_minimum_variance_portfolio,
)
from .portfolio_returns import (
    AssetReturnSeries,
    DatedPortfolioReturnsResult,
    PortfolioPeriodReturnResult,
    ReturnAlignmentPolicy,
    ReturnObservation,
    ReturnMeasure,
    ReturnScalarResult,
    calculate_annualised_return,
    calculate_arithmetic_portfolio_return,
    calculate_cumulative_return,
    calculate_dated_portfolio_returns,
    calculate_geometric_mean_return,
    calculate_weighted_portfolio_return,
)
from .portfolio_risk import (
    PortfolioRiskResult as CovariancePortfolioRiskResult,
    ReturnRiskStatistics,
    calculate_portfolio_risk as calculate_covariance_portfolio_risk,
    calculate_return_risk_statistics,
)

__all__ += [
    "AssetReturnSeries",
    "ReturnObservation",
    "ReturnAlignmentPolicy",
    "PortfolioPeriodReturnResult",
    "DatedPortfolioReturnsResult",
    "ReturnScalarResult",
    "ReturnMeasure",
    "calculate_weighted_portfolio_return",
    "calculate_arithmetic_portfolio_return",
    "calculate_dated_portfolio_returns",
    "calculate_cumulative_return",
    "calculate_geometric_mean_return",
    "calculate_annualised_return",
    "ReturnRiskStatistics",
    "calculate_return_risk_statistics",
    "CovarianceAlignment",
    "CovarianceMatrixResult",
    "CorrelationMatrixResult",
    "calculate_covariance_matrix",
    "calculate_correlation_matrix",
    "covariance_matrix_from_values",
    "CovariancePortfolioRiskResult",
    "calculate_covariance_portfolio_risk",
    "MinimumVariancePortfolioResult",
    "EfficientFrontierResult",
    "calculate_minimum_variance_portfolio",
    "calculate_global_minimum_variance_portfolio",
    "calculate_efficient_frontier",
]


from .stress_testing import (
    PortfolioStressResult,
    StressAssetImpact,
    StressScenarioType,
    calculate_portfolio_stress,
)

__all__ += [
    "StressScenarioType",
    "StressAssetImpact",
    "PortfolioStressResult",
    "calculate_portfolio_stress",
]


from .academic_statistics import (
    DescriptiveStatisticsResult,
    PearsonCorrelationResult,
    SimpleLinearRegressionResult,
    calculate_descriptive_statistics,
    calculate_pearson_correlation,
    calculate_simple_linear_regression,
)

from .trading_comparables import (
    ImpliedSharePriceResult,
    PeerMultipleSummary,
    TradingMultiplesResult,
    calculate_implied_share_price,
    calculate_peer_median_multiple,
    calculate_trading_multiples,
)

__all__ += [
    "DescriptiveStatisticsResult",
    "PearsonCorrelationResult",
    "SimpleLinearRegressionResult",
    "calculate_descriptive_statistics",
    "calculate_pearson_correlation",
    "calculate_simple_linear_regression",
    "ImpliedSharePriceResult",
    "PeerMultipleSummary",
    "TradingMultiplesResult",
    "calculate_implied_share_price",
    "calculate_peer_median_multiple",
    "calculate_trading_multiples",
]

from .money_weighted_returns import (
    DatedCashFlow,
    MoneyWeightedReturnResult,
    calculate_money_weighted_return,
)

__all__ += [
    "DatedCashFlow",
    "MoneyWeightedReturnResult",
    "calculate_money_weighted_return",
]
 
from .equity_liquidity import (
    EquityLiquidityResult,
    LiquidityObservation,
    calculate_equity_liquidity,
)

__all__ += [
    "LiquidityObservation",
    "EquityLiquidityResult",
    "calculate_equity_liquidity",
]
 
from app.domains.factor_scoring import (
    FactorCrossSectionResult,
    FactorDefinition,
    FactorDirection,
    FactorIssuerScore,
    FactorObservation,
    score_factor_cross_section,
)

__all__ += [
    "FactorDirection",
    "FactorDefinition",
    "FactorObservation",
    "FactorIssuerScore",
    "FactorCrossSectionResult",
    "score_factor_cross_section",
]


from .model_validation_integrations import (
    validate_bond_price_result,
    validate_bond_risk_measures_result,
    validate_credit_spread_risk_result,
    validate_portfolio_risk_result,
    validate_ytm_result,
)

__all__ += [
    "validate_portfolio_risk_result",
    "validate_bond_price_result",
    "validate_ytm_result",
    "validate_bond_risk_measures_result",
    "validate_credit_spread_risk_result",
]
