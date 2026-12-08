"""Canonical, deterministic provenance envelopes for valuation runs.

The module does not persist records or run a valuation. Callers pass the exact
assumptions and result returned by a versioned model, together with the
valuation date and currency. Decimal values are serialized as strings; binary
floats are rejected to avoid ambiguous financial snapshots.
"""
from collections.abc import Mapping
from dataclasses import dataclass, fields, is_dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from hashlib import sha256
import json
import re
from typing import Any
from uuid import UUID

from .cost_of_capital import CalculationInputError


@dataclass(frozen=True, slots=True)
class ValuationProvenance:
    model_name: str
    method_version: str
    valuation_date: date
    currency_code: str
    input_snapshot: str
    result_snapshot: str
    input_sha256: str
    result_sha256: str


def create_valuation_provenance(
    *,
    model_name: str,
    method_version: str,
    valuation_date: date,
    currency_code: str,
    inputs: Mapping[str, Any],
    result: object,
) -> ValuationProvenance:
    """Create canonical input/result snapshots and SHA-256 fingerprints.

    The fingerprints bind the model identity, method version, valuation date
    and currency as well as the exact input and result snapshots. They are
    deterministic for equivalent mapping order and preserve Decimal scale
    through string serialization (for example, 1.0 remains distinct from 1.00).
    """
    if not isinstance(model_name, str) or not model_name.strip():
        raise CalculationInputError("model_name must be a non-empty string.")
    if not isinstance(method_version, str) or not method_version.strip():
        raise CalculationInputError("method_version must be a non-empty string.")
    if isinstance(valuation_date, datetime) or not isinstance(valuation_date, date):
        raise CalculationInputError("valuation_date must be a calendar date, not a datetime.")
    if not isinstance(currency_code, str) or re.fullmatch(r"[A-Z]{3}", currency_code) is None:
        raise CalculationInputError("currency_code must be a three-letter uppercase code.")
    if not isinstance(inputs, Mapping) or not inputs:
        raise CalculationInputError("inputs must be a non-empty mapping with named assumptions.")
    if not isinstance(result, Mapping) and not (
        is_dataclass(result) and not isinstance(result, type)
    ):
        raise CalculationInputError("result must be a mapping or calculation result dataclass.")

    canonical_inputs = _canonical_value(inputs)
    canonical_result = _canonical_value(result)
    if not isinstance(canonical_inputs, dict):
        raise CalculationInputError("inputs must be a mapping.")
    metadata = {
        "model_name": model_name.strip(),
        "method_version": method_version.strip(),
        "valuation_date": valuation_date.isoformat(),
        "currency_code": currency_code,
    }
    input_snapshot = _canonical_json({**metadata, "inputs": canonical_inputs})
    result_snapshot = _canonical_json({**metadata, "result": canonical_result})
    return ValuationProvenance(
        model_name=metadata["model_name"],
        method_version=metadata["method_version"],
        valuation_date=valuation_date,
        currency_code=currency_code,
        input_snapshot=input_snapshot,
        result_snapshot=result_snapshot,
        input_sha256=_fingerprint(input_snapshot),
        result_sha256=_fingerprint(result_snapshot),
    )


def _canonical_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise CalculationInputError("Provenance snapshots cannot contain non-finite Decimal values.")
        return str(value)
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise CalculationInputError("Datetime values in provenance snapshots must include a timezone.")
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, Enum):
        return _canonical_value(value.value)
    if isinstance(value, bool) or value is None or isinstance(value, (str, int)):
        return value
    if isinstance(value, float):
        raise CalculationInputError("Binary float values are not permitted in valuation provenance.")
    if is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: _canonical_value(getattr(value, field.name))
            for field in fields(value)
        }
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise CalculationInputError("Provenance mapping keys must be strings.")
        return {key: _canonical_value(value[key]) for key in sorted(value)}
    if isinstance(value, (tuple, list)):
        return [_canonical_value(item) for item in value]
    raise CalculationInputError(
        f"Unsupported provenance value type: {type(value).__name__}."
    )


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def _fingerprint(snapshot: str) -> str:
    return sha256(snapshot.encode("utf-8")).hexdigest()
