"""Deterministic DCF sensitivity and scenario analysis.

This module evaluates explicitly supplied assumptions. It does not assign
scenario probabilities, forecast inputs, retrieve market data, or recommend
an investment action. All monetary values must use one currency and valuation
date; rates are annual Decimal fractions.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from .cost_of_capital import CalculationInputError, _finite_decimal
from .discounted_cash_flow import DCFResult, calculate_dcf

METHOD_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class DCFValuationSensitivity:
    """A two-dimensional per-share value grid.

    Each row corresponds to one terminal growth rate; values within that row
    correspond positionally to wacc_values.
    """

    wacc_values: tuple[Decimal, ...]
    terminal_growth_rates: tuple[Decimal, ...]
    values_per_share: tuple[tuple[Decimal, ...], ...]
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class DCFScenario:
    """One fully specified DCF assumption set with an analyst-defined label."""

    name: str
    forecast_free_cash_flows: tuple[Decimal, ...]
    wacc: Decimal
    terminal_growth_rate: Decimal
    net_debt: Decimal
    diluted_shares: Decimal
    other_claims: Decimal = Decimal("0")
    non_operating_assets: Decimal = Decimal("0")


@dataclass(frozen=True, slots=True)
class DCFScenarioResult:
    name: str
    valuation: DCFResult


def calculate_dcf_sensitivity(
    *,
    forecast_free_cash_flows: Sequence[Decimal],
    wacc_values: Sequence[Decimal],
    terminal_growth_rates: Sequence[Decimal],
    net_debt: Decimal,
    diluted_shares: Decimal,
    other_claims: Decimal = Decimal("0"),
    non_operating_assets: Decimal = Decimal("0"),
) -> DCFValuationSensitivity:
    """Calculate DCF value/share for every supplied WACC-growth pair.

    Input axis order is preserved. Every cell is a complete DCF calculation;
    an invalid pair raises CalculationInputError rather than being hidden or
    represented as zero. Duplicate axis values are rejected to avoid
    ambiguous presentation.
    """
    wacc_axis = _validated_axis("wacc_values", wacc_values)
    growth_axis = _validated_axis("terminal_growth_rates", terminal_growth_rates)

    rows: list[tuple[Decimal, ...]] = []
    for growth in growth_axis:
        row: list[Decimal] = []
        for wacc in wacc_axis:
            result = calculate_dcf(
                forecast_free_cash_flows=forecast_free_cash_flows,
                wacc=wacc,
                terminal_growth_rate=growth,
                net_debt=net_debt,
                diluted_shares=diluted_shares,
                other_claims=other_claims,
                non_operating_assets=non_operating_assets,
            )
            row.append(result.value_per_share)
        rows.append(tuple(row))

    return DCFValuationSensitivity(
        wacc_values=wacc_axis,
        terminal_growth_rates=growth_axis,
        values_per_share=tuple(rows),
    )


def calculate_dcf_scenarios(
    scenarios: Sequence[DCFScenario],
) -> tuple[DCFScenarioResult, ...]:
    """Evaluate named, explicit DCF scenarios in caller-supplied order.

    Names must be non-empty and unique without regard to case or surrounding
    whitespace. Scenario outputs are not probability-weighted.
    """
    if not scenarios:
        raise CalculationInputError("At least one DCF scenario is required.")

    seen_names: set[str] = set()
    results: list[DCFScenarioResult] = []
    for index, scenario in enumerate(scenarios):
        if not isinstance(scenario, DCFScenario):
            raise CalculationInputError(
                f"scenarios[{index}] must be supplied as DCFScenario."
            )
        if not isinstance(scenario.name, str) or not scenario.name.strip():
            raise CalculationInputError(
                f"scenarios[{index}].name must be a non-empty string."
            )
        normalized_name = scenario.name.strip().casefold()
        if normalized_name in seen_names:
            raise CalculationInputError("Scenario names must be unique.")
        seen_names.add(normalized_name)

        valuation = calculate_dcf(
            forecast_free_cash_flows=scenario.forecast_free_cash_flows,
            wacc=scenario.wacc,
            terminal_growth_rate=scenario.terminal_growth_rate,
            net_debt=scenario.net_debt,
            diluted_shares=scenario.diluted_shares,
            other_claims=scenario.other_claims,
            non_operating_assets=scenario.non_operating_assets,
        )
        results.append(
            DCFScenarioResult(name=scenario.name.strip(), valuation=valuation)
        )

    return tuple(results)


def _validated_axis(name: str, values: Sequence[Decimal]) -> tuple[Decimal, ...]:
    if not values:
        raise CalculationInputError(f"{name} must contain at least one value.")
    axis = tuple(
        _finite_decimal(f"{name}[{index}]", value)
        for index, value in enumerate(values)
    )
    if len(set(axis)) != len(axis):
        raise CalculationInputError(f"{name} cannot contain duplicate values.")
    return axis
