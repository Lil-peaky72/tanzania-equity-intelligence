"""Deterministic portfolio-level scenario stress testing.

This first version applies explicit simple-return shocks to each asset. It does
not infer shocks, fetch market data, estimate factor exposures, or simulate
historical crises. All rates are decimal fractions (e.g. -0.20 means -20%).
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from collections.abc import Mapping

from ._portfolio_common import (
    METHOD_VERSION,
    _asset_ids,
    _calculation_context,
    _mapping_values,
    _return_value,
)
from .cost_of_capital import CalculationInputError, _finite_decimal


class StressScenarioType(StrEnum):
    """Distinguish observed historical scenarios from analyst hypotheticals."""

    HISTORICAL = "historical"
    HYPOTHETICAL = "hypothetical"


@dataclass(frozen=True, slots=True)
class StressAssetImpact:
    """One asset's signed contribution to stressed portfolio P&L."""

    asset_id: str
    portfolio_weight: Decimal
    shock_return: Decimal
    profit_loss: Decimal


@dataclass(frozen=True, slots=True)
class PortfolioStressResult:
    """Reproducible result for one explicitly specified stress scenario."""

    scenario_id: str
    scenario_name: str
    scenario_type: StressScenarioType
    initial_portfolio_value: Decimal
    asset_impacts: tuple[StressAssetImpact, ...]
    total_profit_loss: Decimal
    stressed_portfolio_value: Decimal
    portfolio_return: Decimal
    source_reference: str | None
    assumption_notes: str | None
    method_version: str = METHOD_VERSION


def calculate_portfolio_stress(
    *,
    scenario_id: str,
    scenario_name: str,
    scenario_type: StressScenarioType,
    portfolio_value: Decimal,
    weights: Mapping[str, Decimal],
    asset_shocks: Mapping[str, Decimal],
    source_reference: str | None = None,
    assumption_notes: str | None = None,
) -> PortfolioStressResult:
    """Apply a complete set of explicit asset-level simple-return shocks.

    Weights must sum to one and may be negative for portfolios with short
    positions. The same weights and asset universe are used for every shock.
    Missing or extra asset shocks are rejected; they are never imputed.

    HISTORICAL scenarios require a source_reference identifying the evidence
    for the shock set. HYPOTHETICAL scenarios require assumption_notes.
    The function performs no data retrieval or historical-event attribution.
    """
    if not isinstance(scenario_id, str) or not scenario_id.strip():
        raise CalculationInputError("scenario_id must be a non-empty string.")
    if not isinstance(scenario_name, str) or not scenario_name.strip():
        raise CalculationInputError("scenario_name must be a non-empty string.")
    if not isinstance(scenario_type, StressScenarioType):
        raise CalculationInputError("scenario_type must be a StressScenarioType.")

    value = _finite_decimal("portfolio_value", portfolio_value)
    if value <= 0:
        raise CalculationInputError("portfolio_value must be greater than zero.")

    if scenario_type is StressScenarioType.HISTORICAL:
        if not isinstance(source_reference, str) or not source_reference.strip():
            raise CalculationInputError(
                "Historical scenarios require a non-empty source_reference."
            )
    elif not isinstance(assumption_notes, str) or not assumption_notes.strip():
        raise CalculationInputError(
            "Hypothetical scenarios require non-empty assumption_notes."
        )

    if not isinstance(asset_shocks, Mapping) or not asset_shocks:
        raise CalculationInputError("asset_shocks must be a non-empty asset-ID mapping.")

    asset_ids = _asset_ids(tuple(asset_shocks), name="asset_shocks")
    ordered_weights = _mapping_values(
        weights,
        asset_ids,
        name="weights",
        require_fully_invested=True,
    )
    ordered_shocks = tuple(
        _return_value(f"asset_shocks[{asset_id}]", asset_shocks[asset_id])
        for asset_id in asset_ids
    )

    with _calculation_context():
        impacts = tuple(
            StressAssetImpact(
                asset_id=asset_id,
                portfolio_weight=weight,
                shock_return=shock,
                profit_loss=value * weight * shock,
            )
            for asset_id, weight, shock in zip(
                asset_ids, ordered_weights, ordered_shocks, strict=True
            )
        )
        total_profit_loss = sum(
            (impact.profit_loss for impact in impacts),
            Decimal("0"),
        )
        stressed_value = value + total_profit_loss
        portfolio_return = total_profit_loss / value

    return PortfolioStressResult(
        scenario_id=scenario_id.strip(),
        scenario_name=scenario_name.strip(),
        scenario_type=scenario_type,
        initial_portfolio_value=value,
        asset_impacts=impacts,
        total_profit_loss=total_profit_loss,
        stressed_portfolio_value=stressed_value,
        portfolio_return=portfolio_return,
        source_reference=source_reference.strip() if source_reference else None,
        assumption_notes=assumption_notes.strip() if assumption_notes else None,
    )
