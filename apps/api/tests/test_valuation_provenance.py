from datetime import date, datetime, UTC
from decimal import Decimal

import pytest

from app.domains.quantitative_finance.cost_of_capital import CalculationInputError
from app.domains.quantitative_finance.discounted_cash_flow import calculate_dcf
from app.domains.quantitative_finance.valuation_provenance import (
    create_valuation_provenance,
)

D = Decimal


def _dcf_result():
    return calculate_dcf(
        forecast_free_cash_flows=(D("100"), D("120"), D("140")),
        wacc=D("0.10"),
        terminal_growth_rate=D("0.03"),
        net_debt=D("50"),
        diluted_shares=D("10"),
    )


def test_valuation_provenance_is_deterministic_across_mapping_order() -> None:
    result = _dcf_result()
    first = create_valuation_provenance(
        model_name="FCFF DCF",
        method_version=result.method_version,
        valuation_date=date(2026, 12, 8),
        currency_code="TZS",
        inputs={
            "wacc": D("0.10"),
            "forecast_free_cash_flows": (D("100"), D("120"), D("140")),
            "terminal_growth_rate": D("0.03"),
        },
        result=result,
    )
    second = create_valuation_provenance(
        model_name="FCFF DCF",
        method_version=result.method_version,
        valuation_date=date(2026, 12, 8),
        currency_code="TZS",
        inputs={
            "terminal_growth_rate": D("0.03"),
            "forecast_free_cash_flows": (D("100"), D("120"), D("140")),
            "wacc": D("0.10"),
        },
        result=result,
    )

    assert first.input_snapshot == second.input_snapshot
    assert first.result_snapshot == second.result_snapshot
    assert first.input_sha256 == second.input_sha256
    assert first.result_sha256 == second.result_sha256
    assert len(first.input_sha256) == 64
    assert '"currency_code":"TZS"' in first.input_snapshot
    assert '"value_per_share"' in first.result_snapshot


def test_valuation_provenance_changes_when_assumptions_or_context_change() -> None:
    result = _dcf_result()
    base = create_valuation_provenance(
        model_name="FCFF DCF",
        method_version="1.0.0",
        valuation_date=date(2026, 12, 8),
        currency_code="TZS",
        inputs={"wacc": D("0.10")},
        result=result,
    )
    changed_input = create_valuation_provenance(
        model_name="FCFF DCF",
        method_version="1.0.0",
        valuation_date=date(2026, 12, 8),
        currency_code="TZS",
        inputs={"wacc": D("0.11")},
        result=result,
    )
    changed_context = create_valuation_provenance(
        model_name="FCFF DCF",
        method_version="1.0.0",
        valuation_date=date(2026, 12, 9),
        currency_code="TZS",
        inputs={"wacc": D("0.10")},
        result=result,
    )
    assert base.input_sha256 != changed_input.input_sha256
    assert base.input_sha256 != changed_context.input_sha256
    assert base.result_sha256 != changed_context.result_sha256


def test_valuation_provenance_preserves_decimal_scale() -> None:
    first = create_valuation_provenance(
        model_name="Test",
        method_version="1",
        valuation_date=date(2026, 1, 1),
        currency_code="TZS",
        inputs={"assumption": D("1.0")},
        result={"value": D("2.0")},
    )
    second = create_valuation_provenance(
        model_name="Test",
        method_version="1",
        valuation_date=date(2026, 1, 1),
        currency_code="TZS",
        inputs={"assumption": D("1.00")},
        result={"value": D("2.0")},
    )
    assert first.input_sha256 != second.input_sha256


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"currency_code": "tzs"}, "three-letter uppercase"),
        ({"currency_code": "TANZ"}, "three-letter uppercase"),
        ({"valuation_date": datetime(2026, 1, 1, tzinfo=UTC)}, "calendar date"),
        ({"model_name": " "}, "model_name"),
        ({"method_version": ""}, "method_version"),
        ({"inputs": {}}, "non-empty mapping"),
        ({"inputs": {"wacc": 0.1}}, "Binary float"),
        ({"inputs": {"wacc": D("NaN")}}, "non-finite"),
        ({"result": {"value": 1.5}}, "Binary float"),
    ],
)
def test_valuation_provenance_rejects_ambiguous_or_invalid_values(
    overrides: dict[str, object], message: str
) -> None:
    values: dict[str, object] = {
        "model_name": "FCFF DCF",
        "method_version": "1.0.0",
        "valuation_date": date(2026, 12, 8),
        "currency_code": "TZS",
        "inputs": {"wacc": D("0.10")},
        "result": {"value": D("12.34")},
    }
    values.update(overrides)
    with pytest.raises(CalculationInputError, match=message):
        create_valuation_provenance(**values)  # type: ignore[arg-type]


def test_valuation_provenance_requires_structured_result_snapshot() -> None:
    with pytest.raises(CalculationInputError, match="mapping or calculation result dataclass"):
        create_valuation_provenance(
            model_name="FCFF DCF",
            method_version="1.0.0",
            valuation_date=date(2026, 12, 8),
            currency_code="TZS",
            inputs={"wacc": D("0.10")},
            result="not a structured calculation result",
        )
