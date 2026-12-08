"""Shared validation for finite decimal values at the HTTP request boundary."""

from decimal import Decimal
from typing import Any


def first_non_finite_decimal(value: Any, *, path: str = "") -> str | None:
    """Return the dotted/indexed path of the first NaN or infinite Decimal.

    Pydantic request models are dumped in Python mode before this helper is
    called, so nested models, mappings, and sequences are traversed uniformly.
    """
    if isinstance(value, Decimal):
        return path or "request" if not value.is_finite() else None

    if isinstance(value, dict):
        for key, item in value.items():
            child_path = f"{path}.{key}" if path else str(key)
            invalid_path = first_non_finite_decimal(item, path=child_path)
            if invalid_path is not None:
                return invalid_path
        return None

    if isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            child_path = f"{path}[{index}]"
            invalid_path = first_non_finite_decimal(item, path=child_path)
            if invalid_path is not None:
                return invalid_path
    return None
