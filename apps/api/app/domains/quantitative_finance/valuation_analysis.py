"""Deterministic DCF and DDM sensitivity and scenario analysis.

This module evaluates explicitly supplied assumptions. It does not assign
scenario probabilities, forecast inputs, retrieve market data, or recommend
an investment action. All monetary values must use one currency and valuation
date; rates are annual Decimal fractions.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, Sequence

from .cost_of_capital import CalculationInputError, _finite_decimal
from .discounted_cash_flow import DCFResult, calculate_dcf
from .dividend_discount import (
    DDMResult,
    calculate_gordon_growth_ddm,
    calculate_multistage_ddm,
)

METHOD_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class DCFValuationSensitivity:
    """Two-dimensional DCF value/share grid; rows are growth, columns WACC."""

    wacc_values: tuple[Decimal, ...]
    terminal_growth_rates: tuple[Decimal, ...]
    values_per_share: tuple[tuple[Decimal, ...], ...]
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class DDMValuationSensitivity:
    """Two-dimensional DDM value/share grid; rows are growth, columns Ke."""

    cost_of_equity_values: tuple[Decimal, ...]
    growth_rates: tuple[Decimal, ...]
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


@dataclass(frozen=True, slots=True)
class GordonDDMScenario:
    """One explicitly specified constant-growth dividend valuation."""

    name: str
    next_dividend_per_share: Decimal
    cost_of_equity: Decimal
    perpetual_growth_rate: Decimal


@dataclass(frozen=True, slots=True)
class MultistageDDMScenario:
    """One explicitly specified multi-stage dividend valuation."""

    name: str
    forecast_dividends_per_share: tuple[Decimal, ...]
    cost_of_equity: Decimal
    terminal_growth_rate: Decimal


@dataclass(frozen=True, slots=True)
class DDMScenarioResult:
    name: str
    valuation: DDMResult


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

    Invalid pairs raise CalculationInputError; they are never hidden,
    interpolated, or represented as zero.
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


def calculate_gordon_growth_ddm_sensitivity(
    *,
    next_dividend_per_share: Decimal,
    cost_of_equity_values: Sequence[Decimal],
    growth_rates: Sequence[Decimal],
) -> DDMValuationSensitivity:
    """Calculate Gordon-growth DDM value/share over supplied Ke and g axes."""
    return _calculate_ddm_sensitivity(
        cost_of_equity_values=cost_of_equity_values,
        growth_rates=growth_rates,
        calculator=lambda ke, growth: calculate_gordon_growth_ddm(
            next_dividend_per_share=next_dividend_per_share,
            cost_of_equity=ke,
            perpetual_growth_rate=growth,
        ),
    )


def calculate_multistage_ddm_sensitivity(
    *,
    forecast_dividends_per_share: Sequence[Decimal],
    cost_of_equity_values: Sequence[Decimal],
    growth_rates: Sequence[Decimal],
) -> DDMValuationSensitivity:
    """Calculate multi-stage DDM value/share over supplied Ke and g axes."""
    return _calculate_ddm_sensitivity(
        cost_of_equity_values=cost_of_equity_values,
        growth_rates=growth_rates,
        calculator=lambda ke, growth: calculate_multistage_ddm(
            forecast_dividends_per_share=forecast_dividends_per_share,
            cost_of_equity=ke,
            terminal_growth_rate=growth,
        ),
    )


def calculate_dcf_scenarios(
    scenarios: Sequence[DCFScenario],
) -> tuple[DCFScenarioResult, ...]:
    """Evaluate named, explicit DCF scenarios in caller-supplied order."""
    if not scenarios:
        raise CalculationInputError("At least one DCF scenario is required.")
    seen_names: set[str] = set()
    results: list[DCFScenarioResult] = []
    for index, scenario in enumerate(scenarios):
        if not isinstance(scenario, DCFScenario):
            raise CalculationInputError(
                f"scenarios[{index}] must be supplied as DCFScenario."
            )
        name = _validated_scenario_name(scenario.name, index, seen_names)
        valuation = calculate_dcf(
            forecast_free_cash_flows=scenario.forecast_free_cash_flows,
            wacc=scenario.wacc,
            terminal_growth_rate=scenario.terminal_growth_rate,
            net_debt=scenario.net_debt,
            diluted_shares=scenario.diluted_shares,
            other_claims=scenario.other_claims,
            non_operating_assets=scenario.non_operating_assets,
        )
        results.append(DCFScenarioResult(name=name, valuation=valuation))
    return tuple(results)


def calculate_ddm_scenarios(
    scenarios: Sequence[GordonDDMScenario | MultistageDDMScenario],
) -> tuple[DDMScenarioResult, ...]:
    """Evaluate Gordon and multi-stage DDM scenarios without probabilities."""
    if not scenarios:
        raise CalculationInputError("At least one DDM scenario is required.")
    seen_names: set[str] = set()
    results: list[DDMScenarioResult] = []
    for index, scenario in enumerate(scenarios):
        if not isinstance(scenario, (GordonDDMScenario, MultistageDDMScenario)):
            raise CalculationInputError(
                f"scenarios[{index}] must be a supported DDM scenario."
            )
        name = _validated_scenario_name(scenario.name, index, seen_names)
        if isinstance(scenario, GordonDDMScenario):
            valuation = calculate_gordon_growth_ddm(
                next_dividend_per_share=scenario.next_dividend_per_share,
                cost_of_equity=scenario.cost_of_equity,
                perpetual_growth_rate=scenario.perpetual_growth_rate,
            )
        else:
            valuation = calculate_multistage_ddm(
                forecast_dividends_per_share=scenario.forecast_dividends_per_share,
                cost_of_equity=scenario.cost_of_equity,
                terminal_growth_rate=scenario.terminal_growth_rate,
            )
        results.append(DDMScenarioResult(name=name, valuation=valuation))
    return tuple(results)


def _calculate_ddm_sensitivity(
    *,
    cost_of_equity_values: Sequence[Decimal],
    growth_rates: Sequence[Decimal],
    calculator: Callable[[Decimal, Decimal], DDMResult],
) -> DDMValuationSensitivity:
    ke_axis = _validated_axis("cost_of_equity_values", cost_of_equity_values)
    growth_axis = _validated_axis("growth_rates", growth_rates)
    rows: list[tuple[Decimal, ...]] = []
    for growth in growth_axis:
        row: list[Decimal] = []
        for ke in ke_axis:
            row.append(calculator(ke, growth).value_per_share)
        rows.append(tuple(row))
    return DDMValuationSensitivity(
        cost_of_equity_values=ke_axis,
        growth_rates=growth_axis,
        values_per_share=tuple(rows),
    )


def _validated_scenario_name(
    value: str, index: int, seen_names: set[str]
) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CalculationInputError(
            f"scenarios[{index}].name must be a non-empty string."
        )
    name = value.strip()
    normalized = name.casefold()
    if normalized in seen_names:
        raise CalculationInputError("Scenario names must be unique.")
    seen_names.add(normalized)
    return name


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
