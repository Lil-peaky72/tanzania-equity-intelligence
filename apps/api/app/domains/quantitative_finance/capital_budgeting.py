"""Deterministic capital-budgeting metrics using explicit periodic cash flows.

Cash flows are equally spaced. Period zero is the valuation date; subsequent
cash flows occur at the end of each period. Rates are decimal fractions.
This module does not forecast cash flows, infer probabilities, or recommend
investment decisions.
"""
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from .cost_of_capital import CalculationInputError, _finite_decimal

METHOD_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class NetPresentValueResult:
    cash_flows: tuple[Decimal, ...]
    discount_rate: Decimal
    net_present_value: Decimal
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class MIRRResult:
    cash_flows: tuple[Decimal, ...]
    finance_rate: Decimal
    reinvestment_rate: Decimal
    present_value_of_negative_cash_flows: Decimal
    future_value_of_positive_cash_flows: Decimal
    modified_internal_rate_of_return: Decimal
    method_version: str = METHOD_VERSION


@dataclass(frozen=True, slots=True)
class PaybackResult:
    cash_flows: tuple[Decimal, ...]
    periods_to_recovery: Decimal | None
    recovered: bool
    discounted: bool
    discount_rate: Decimal | None = None
    method_version: str = METHOD_VERSION


def calculate_npv(
    cash_flows: Sequence[Decimal], *, discount_rate: Decimal
) -> NetPresentValueResult:
    """Calculate NPV including period-zero cash flow, without shifting dates."""
    values = _cash_flows(cash_flows)
    rate = _rate("discount_rate", discount_rate)
    one_plus_rate = Decimal("1") + rate
    npv = sum(
        (flow / (one_plus_rate ** period) for period, flow in enumerate(values)),
        Decimal("0"),
    )
    return NetPresentValueResult(
        cash_flows=values, discount_rate=rate, net_present_value=npv
    )


def calculate_mirr(
    cash_flows: Sequence[Decimal],
    *,
    finance_rate: Decimal,
    reinvestment_rate: Decimal,
) -> MIRRResult:
    """Calculate MIRR by discounting outflows and compounding inflows.

    The first cash flow is at period zero and the final cash flow at period N.
    At least one negative and one positive cash flow are required. Unlike IRR,
    MIRR uses separately stated finance and reinvestment rates and returns one
    result for this convention.
    """
    values = _cash_flows(cash_flows)
    finance = _rate("finance_rate", finance_rate)
    reinvestment = _rate("reinvestment_rate", reinvestment_rate)
    if not any(value < 0 for value in values):
        raise CalculationInputError("MIRR requires at least one negative cash flow.")
    if not any(value > 0 for value in values):
        raise CalculationInputError("MIRR requires at least one positive cash flow.")

    finance_base = Decimal("1") + finance
    reinvestment_base = Decimal("1") + reinvestment
    periods = len(values) - 1
    pv_outflows = sum(
        (
            -flow / (finance_base ** period)
            for period, flow in enumerate(values)
            if flow < 0
        ),
        Decimal("0"),
    )
    fv_inflows = sum(
        (
            flow * (reinvestment_base ** (periods - period))
            for period, flow in enumerate(values)
            if flow > 0
        ),
        Decimal("0"),
    )
    if pv_outflows <= 0 or fv_inflows <= 0:
        raise CalculationInputError("MIRR requires positive present value of outflows and future value of inflows.")
    mirr = ((fv_inflows / pv_outflows).ln() / Decimal(periods)).exp() - Decimal("1")
    return MIRRResult(
        cash_flows=values,
        finance_rate=finance,
        reinvestment_rate=reinvestment,
        present_value_of_negative_cash_flows=pv_outflows,
        future_value_of_positive_cash_flows=fv_inflows,
        modified_internal_rate_of_return=mirr,
    )


def calculate_payback_period(cash_flows: Sequence[Decimal]) -> PaybackResult:
    """Return simple payback in periods, linearly interpolating the recovery period.

    Interpolation assumes cash flows accrue evenly within the recovery period.
    If cumulative cash flow never reaches zero, periods_to_recovery is None.
    """
    values = _cash_flows(cash_flows)
    return _payback(values, discounted=False, discount_rate=None)


def calculate_discounted_payback_period(
    cash_flows: Sequence[Decimal], *, discount_rate: Decimal
) -> PaybackResult:
    """Return discounted payback using end-period discounting and interpolation."""
    values = _cash_flows(cash_flows)
    rate = _rate("discount_rate", discount_rate)
    base = Decimal("1") + rate
    discounted = tuple(
        flow / (base ** period) for period, flow in enumerate(values)
    )
    return _payback(discounted, discounted=True, discount_rate=rate, original=values)


def _payback(
    values: tuple[Decimal, ...],
    *,
    discounted: bool,
    discount_rate: Decimal | None,
    original: tuple[Decimal, ...] | None = None,
) -> PaybackResult:
    cumulative = values[0]
    recovery: Decimal | None = Decimal("0") if cumulative >= 0 else None
    if recovery is None:
        for period, flow in enumerate(values[1:], start=1):
            previous = cumulative
            cumulative += flow
            if previous < 0 and cumulative >= 0:
                if flow <= 0:
                    raise CalculationInputError("Payback recovery requires a positive recovery-period cash flow.")
                recovery = Decimal(period - 1) + (-previous / flow)
                break
    return PaybackResult(
        cash_flows=original if original is not None else values,
        periods_to_recovery=recovery,
        recovered=recovery is not None,
        discounted=discounted,
        discount_rate=discount_rate,
    )


def _cash_flows(values: Sequence[Decimal]) -> tuple[Decimal, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise CalculationInputError("cash_flows must be a sequence of Decimals.")
    if len(values) < 2:
        raise CalculationInputError("At least two periodic cash flows are required.")
    return tuple(
        _finite_decimal(f"cash_flows[{index}]", value)
        for index, value in enumerate(values)
    )


def _rate(name: str, value: Decimal) -> Decimal:
    rate = _finite_decimal(name, value)
    if rate <= Decimal("-1"):
        raise CalculationInputError(f"{name} must be greater than -100%.")
    return rate
