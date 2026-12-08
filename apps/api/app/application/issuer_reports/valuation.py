"""Build a reproducible FCFF DCF only from explicitly selected approved facts.

No concept taxonomy is inferred here: callers map model inputs to concept codes
and supply the forecast assumptions. Every selected fact must be the exact
approved candidate/revision for the report period and currency requested.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Mapping, Sequence

from pydantic import BaseModel, ConfigDict, Field

from app.domains.governance.issuer_report import IssuerReport
from app.domains.quantitative_finance.discounted_cash_flow import (
    DCFResult,
    calculate_dcf,
)
from app.domains.quantitative_finance.valuation_provenance import (
    ValuationProvenance,
    create_valuation_provenance,
)


class ApprovedObservationValuationError(ValueError):
    """An approved observation cannot safely be used for the requested model."""


class ApprovedObservationDCFRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)

    period_start: date
    period_end: date
    valuation_date: date
    currency_code: str = Field(pattern=r"^[A-Z]{3}$")
    monetary_unit: str = Field(min_length=1, max_length=40)
    share_unit: str = Field(min_length=1, max_length=40)

    free_cash_flow_concept_code: str = Field(pattern=r"^[A-Z][A-Z0-9_.-]{1,63}$")
    net_debt_concept_code: str = Field(pattern=r"^[A-Z][A-Z0-9_.-]{1,63}$")
    diluted_shares_concept_code: str = Field(pattern=r"^[A-Z][A-Z0-9_.-]{1,63}$")
    other_claims_concept_code: str | None = Field(default=None, pattern=r"^[A-Z][A-Z0-9_.-]{1,63}$")
    non_operating_assets_concept_code: str | None = Field(default=None, pattern=r"^[A-Z][A-Z0-9_.-]{1,63}$")

    forecast_growth_rates: tuple[Decimal, ...] = Field(min_length=1, max_length=20)
    wacc: Decimal
    terminal_growth_rate: Decimal


@dataclass(frozen=True, slots=True)
class ApprovedObservationDCFResult:
    calculation: str
    methodology_version: str
    result: DCFResult
    provenance: ValuationProvenance
    source_observations: tuple[dict[str, Any], ...]


_SCALE_FACTORS = {
    "unit": Decimal("1"),
    "units": Decimal("1"),
    "actual": Decimal("1"),
    "ones": Decimal("1"),
    "thousand": Decimal("1000"),
    "thousands": Decimal("1000"),
    "000": Decimal("1000"),
    "million": Decimal("1000000"),
    "millions": Decimal("1000000"),
    "mn": Decimal("1000000"),
    "billion": Decimal("1000000000"),
    "billions": Decimal("1000000000"),
    "bn": Decimal("1000000000"),
}


def _scale_factor(observation: Mapping[str, Any]) -> Decimal:
    raw = observation.get("scale")
    key = str(raw or "").strip().lower()
    factor = _SCALE_FACTORS.get(key)
    if factor is None:
        raise ApprovedObservationValuationError(
            f"Unsupported scale {raw!r} for approved observation "
            f"{observation.get('candidate_id')}; use a documented scale before valuation."
        )
    return factor


def _select_observation(
    observations: Sequence[Mapping[str, Any]],
    *,
    concept_code: str,
    issuer_code: str,
    period_start: date,
    period_end: date,
) -> Mapping[str, Any]:
    matches = [
        item for item in observations
        if item.get("concept_code") == concept_code
        and item.get("issuer_code") == issuer_code
        and item.get("period_start") == period_start
        and item.get("period_end") == period_end
    ]
    if not matches:
        raise ApprovedObservationValuationError(
            f"No approved observation found for concept {concept_code} "
            f"and period {period_start.isoformat()} to {period_end.isoformat()}."
        )
    if len(matches) != 1:
        raise ApprovedObservationValuationError(
            f"Concept {concept_code} has multiple approved observations for the "
            "selected period; resolve the ambiguity before valuation."
        )
    selected = matches[0]
    if selected.get("value") is None:
        raise ApprovedObservationValuationError(
            f"Approved observation {concept_code} has no numeric value."
        )
    if not selected.get("revision_id") and selected.get("missing_reason"):
        raise ApprovedObservationValuationError(
            f"Approved observation {concept_code} is marked missing."
        )
    return selected


def _decimal_value(observation: Mapping[str, Any], *, label: str) -> Decimal:
    value = observation.get("value")
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ApprovedObservationValuationError(
            f"Approved observation for {label} must contain a finite decimal value."
        )
    return value * _scale_factor(observation)


def _lineage_record(observation: Mapping[str, Any]) -> dict[str, Any]:
    """Keep public provenance metadata; never expose private storage keys."""
    return {
        "candidate_id": str(observation["candidate_id"]),
        "concept_code": observation["concept_code"],
        "period_start": observation["period_start"].isoformat(),
        "period_end": observation["period_end"].isoformat(),
        "value": str(observation["value"]) if observation["value"] is not None else None,
        "currency_code": observation.get("currency_code"),
        "unit": observation.get("unit"),
        "scale": observation.get("scale"),
        "revision_id": str(observation["revision_id"]) if observation.get("revision_id") else None,
        "validation_report_id": str(observation["validation_report_id"]) if observation.get("validation_report_id") else None,
        "approved_by": observation.get("approved_by"),
        "approved_at": observation["decided_at"].isoformat() if observation.get("decided_at") else None,
        "source_name": observation.get("source_name"),
        "source_title": observation.get("source_title"),
        "source_url": str(observation["source_url"]) if observation.get("source_url") else None,
        "source_sha256": observation.get("source_sha256"),
        "source_locator": observation.get("source_locator"),
        "rights_status": observation.get("rights_status"),
    }


def calculate_dcf_from_approved_observations(
    *,
    report: IssuerReport,
    observations: Sequence[Mapping[str, Any]],
    request: ApprovedObservationDCFRequest,
) -> ApprovedObservationDCFResult:
    """Project explicit FCFF growth assumptions from an approved historical base.

    The report's approved historical FCFF is the base-year anchor. Each
    supplied growth rate creates one explicit forecast year. Net debt, shares,
    and optional claims/assets are selected from approved observations for the
    same report period. No ratios, growth, or missing values are inferred.
    """
    if request.period_start != report.period_start or request.period_end != report.period_end:
        raise ApprovedObservationValuationError(
            "Selected observation period must exactly match the registered issuer report period."
        )
    if request.valuation_date < request.period_end:
        raise ApprovedObservationValuationError(
            "Valuation date cannot precede the approved financial statement period end."
        )
    if request.currency_code != report.reporting_currency:
        raise ApprovedObservationValuationError(
            "Requested valuation currency must match the issuer report reporting currency."
        )

    concept_codes = [
        request.free_cash_flow_concept_code,
        request.net_debt_concept_code,
        request.diluted_shares_concept_code,
        request.other_claims_concept_code,
        request.non_operating_assets_concept_code,
    ]
    present_codes = [code for code in concept_codes if code is not None]
    if len(present_codes) != len(set(present_codes)):
        raise ApprovedObservationValuationError(
            "Each DCF input must map to a distinct approved observation concept code."
        )

    selected: dict[str, Mapping[str, Any]] = {}
    for field_name, code in (
        ("free_cash_flow", request.free_cash_flow_concept_code),
        ("net_debt", request.net_debt_concept_code),
        ("diluted_shares", request.diluted_shares_concept_code),
        ("other_claims", request.other_claims_concept_code),
        ("non_operating_assets", request.non_operating_assets_concept_code),
    ):
        if code is None:
            continue
        selected[field_name] = _select_observation(
            observations,
            concept_code=code,
            issuer_code=report.issuer_code,
            period_start=request.period_start,
            period_end=request.period_end,
        )

    monetary_fields = ("free_cash_flow", "net_debt", "other_claims", "non_operating_assets")
    monetary_observations = [
        selected[field] for field in monetary_fields if field in selected
    ]
    for observation in monetary_observations:
        if observation.get("currency_code") != request.currency_code:
            raise ApprovedObservationValuationError(
                f"Approved observation {observation.get('concept_code')} has a missing or mismatched currency."
            )
        if observation.get("unit") != request.monetary_unit:
            raise ApprovedObservationValuationError(
                f"Approved observation {observation.get('concept_code')} does not match the declared monetary unit."
            )
    shares_observation = selected["diluted_shares"]
    if shares_observation.get("unit") != request.share_unit:
        raise ApprovedObservationValuationError(
            "Diluted-shares observation does not match the declared share unit."
        )

    base_fcf = _decimal_value(selected["free_cash_flow"], label="free cash flow")
    if base_fcf <= 0:
        raise ApprovedObservationValuationError(
            "Historical free cash flow must be positive to project this growth-based FCFF model."
        )
    growth_rates = tuple(request.forecast_growth_rates)
    forecast: list[Decimal] = []
    prior = base_fcf
    for index, growth in enumerate(growth_rates, start=1):
        if not growth.is_finite() or growth <= Decimal("-1"):
            raise ApprovedObservationValuationError(
                f"Forecast growth rate {index} must be finite and greater than -100%."
            )
        prior = prior * (Decimal("1") + growth)
        forecast.append(prior)

    net_debt = _decimal_value(selected["net_debt"], label="net debt")
    shares = _decimal_value(shares_observation, label="diluted shares")
    other_claims = (
        _decimal_value(selected["other_claims"], label="other claims")
        if "other_claims" in selected else Decimal("0")
    )
    non_operating_assets = (
        _decimal_value(selected["non_operating_assets"], label="non-operating assets")
        if "non_operating_assets" in selected else Decimal("0")
    )

    calculation_inputs = {
        "historical_base_free_cash_flow": base_fcf,
        "forecast_growth_rates": growth_rates,
        "forecast_free_cash_flows": tuple(forecast),
        "wacc": request.wacc,
        "terminal_growth_rate": request.terminal_growth_rate,
        "net_debt": net_debt,
        "diluted_shares": shares,
        "other_claims": other_claims,
        "non_operating_assets": non_operating_assets,
        "observation_period_start": request.period_start,
        "observation_period_end": request.period_end,
        "selected_concept_codes": {
            field: selected[field]["concept_code"] for field in selected
        },
        "selected_candidate_ids": {
            field: str(selected[field]["candidate_id"]) for field in selected
        },
    }
    result = calculate_dcf(
        forecast_free_cash_flows=forecast,
        wacc=request.wacc,
        terminal_growth_rate=request.terminal_growth_rate,
        net_debt=net_debt,
        diluted_shares=shares,
        other_claims=other_claims,
        non_operating_assets=non_operating_assets,
    )
    lineage = tuple(_lineage_record(item) for item in selected.values())
    provenance_inputs = {
        **calculation_inputs,
        "source_observations": lineage,
        "monetary_unit": request.monetary_unit,
        "share_unit": request.share_unit,
    }
    provenance = create_valuation_provenance(
        model_name="FCFF DCF from approved issuer observations",
        method_version=result.method_version,
        valuation_date=request.valuation_date,
        currency_code=request.currency_code,
        inputs=provenance_inputs,
        result=result,
    )
    return ApprovedObservationDCFResult(
        calculation="approved_observation_fcff_dcf",
        methodology_version=result.method_version,
        result=result,
        provenance=provenance,
        source_observations=lineage,
    )
