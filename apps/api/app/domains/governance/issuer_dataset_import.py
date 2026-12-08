"""Convert source-linked issuer fact captures into pending governance candidates.

This adapter deliberately does not approve, persist, or publish observations.
The caller must supply actual retrieval and submission timestamps and a
responsible submitter. Source publication dates remain unset unless evidenced.
"""
from collections.abc import Mapping
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
import re
from typing import Any

from pydantic import ValidationError

from .models import ObservationCandidate, SourceReference


class IssuerDatasetImportError(ValueError):
    """Raised when an issuer facts dataset cannot be safely imported."""


_YEAR_PATTERN = re.compile(r"^FY(\d{4})$")
_CONCEPT_PATTERN = re.compile(r"^[A-Z][A-Z0-9_.-]{1,63}$")


def import_issuer_financial_dataset(
    payload: Mapping[str, Any],
    *,
    submitted_by: str,
    submitted_at: datetime,
    retrieved_at: datetime,
) -> tuple[ObservationCandidate, ...]:
    """Convert a captured dataset into pending observation candidates.

    No source is assumed approved. This adapter only validates the capture
    envelope and constructs immutable candidates for the existing review flow.
    It does not persist them or create validation/approval decisions.
    """
    if not isinstance(payload, Mapping):
        raise IssuerDatasetImportError("Dataset payload must be a mapping.")
    if not isinstance(submitted_by, str) or not submitted_by.strip():
        raise IssuerDatasetImportError("submitted_by is required.")
    for field_name, timestamp in (
        ("submitted_at", submitted_at),
        ("retrieved_at", retrieved_at),
    ):
        if (
            not isinstance(timestamp, datetime)
            or timestamp.tzinfo is None
            or timestamp.utcoffset() is None
        ):
            raise IssuerDatasetImportError(f"{field_name} must be timezone-aware.")
    if retrieved_at > submitted_at:
        raise IssuerDatasetImportError("retrieved_at cannot follow submitted_at.")

    if payload.get("status") != "research_capture_not_approved_for_publication":
        raise IssuerDatasetImportError(
            "Only explicitly unapproved research-capture datasets may be imported."
        )
    period = payload.get("reporting_period")
    match = _YEAR_PATTERN.fullmatch(period) if isinstance(period, str) else None
    if match is None:
        raise IssuerDatasetImportError("reporting_period must use FY followed by four digits.")
    year = int(match.group(1))
    period_start = date(year, 1, 1)
    period_end = date(year, 12, 31)

    currency = payload.get("currency")
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise IssuerDatasetImportError("currency must be a three-letter uppercase code.")
    issuers = payload.get("issuers")
    if not isinstance(issuers, list) or not issuers:
        raise IssuerDatasetImportError("Dataset must contain a non-empty issuers list.")

    candidates: list[ObservationCandidate] = []
    seen: set[tuple[str, str]] = set()
    for issuer in issuers:
        if not isinstance(issuer, Mapping):
            raise IssuerDatasetImportError("Each issuer entry must be a mapping.")
        issuer_code = issuer.get("issuer_code")
        if not isinstance(issuer_code, str) or not issuer_code.strip():
            raise IssuerDatasetImportError("Each issuer requires issuer_code.")
        source = issuer.get("source")
        if not isinstance(source, Mapping):
            raise IssuerDatasetImportError(f"{issuer_code} requires source metadata.")
        source_url = source.get("url")
        title = source.get("title")
        publisher = source.get("publisher")
        if not all(isinstance(value, str) and value.strip() for value in (
            source_url, title, publisher
        )):
            raise IssuerDatasetImportError(
                f"{issuer_code} source requires title, publisher, and URL."
            )
        facts = issuer.get("facts")
        if not isinstance(facts, list) or not facts:
            raise IssuerDatasetImportError(f"{issuer_code} requires a non-empty facts list.")

        for fact in facts:
            if not isinstance(fact, Mapping):
                raise IssuerDatasetImportError(f"{issuer_code} fact entries must be mappings.")
            metric = fact.get("metric")
            if not isinstance(metric, str) or not metric.strip():
                raise IssuerDatasetImportError(f"{issuer_code} fact requires a metric.")
            concept_code = metric.upper()
            if not _CONCEPT_PATTERN.fullmatch(concept_code):
                raise IssuerDatasetImportError(f"Invalid metric code: {metric!r}.")
            key = (issuer_code, concept_code)
            if key in seen:
                raise IssuerDatasetImportError(
                    f"Duplicate metric {concept_code} for issuer {issuer_code}."
                )
            seen.add(key)

            raw_value = fact.get("value")
            if not isinstance(raw_value, str):
                raise IssuerDatasetImportError(
                    f"{issuer_code}/{metric} value must be a decimal string."
                )
            try:
                value = Decimal(raw_value)
            except InvalidOperation as exc:
                raise IssuerDatasetImportError(
                    f"{issuer_code}/{metric} value is not a valid decimal."
                ) from exc
            if not value.is_finite():
                raise IssuerDatasetImportError(
                    f"{issuer_code}/{metric} value must be finite."
                )

            unit = fact.get("unit")
            locator = fact.get("source_locator")
            scope = fact.get("scope")
            if not all(isinstance(item, str) and item.strip() for item in (
                unit, locator, scope
            )):
                raise IssuerDatasetImportError(
                    f"{issuer_code}/{metric} requires unit, scope, and source_locator."
                )
            # Unit interpretation is deliberately closed-world: unknown or
            # mismatched units must never be silently relabelled as generic units.
            supported_units = {
                f"{currency} billion": (currency, "billion"),
                f"{currency} million": (currency, "million"),
                f"{currency} per share": (currency, "per_share"),
                "percent": (None, "percent"),
            }
            if unit != unit.strip() or unit not in supported_units:
                allowed = ", ".join(sorted(supported_units))
                raise IssuerDatasetImportError(
                    f"{issuer_code}/{metric} has unsupported measurement unit "
                    f"{unit!r}; expected one of: {allowed}."
                )
            fact_currency, scale = supported_units[unit]
            try:
                source_reference = SourceReference(
                    source_name=publisher,
                    source_url=source_url,
                    document_title=title,
                    retrieved_at=retrieved_at,
                    locator=locator,
                )
                candidate = ObservationCandidate(
                    concept_code=concept_code,
                    issuer_code=issuer_code,
                    period_start=period_start,
                    period_end=period_end,
                    value=value,
                    currency_code=fact_currency,
                    unit=unit,
                    scale=scale,
                    reported_label=metric.replace("_", " ").title(),
                    source=source_reference,
                    submitted_by=submitted_by,
                    submitted_at=submitted_at,
                )
            except ValidationError as exc:
                raise IssuerDatasetImportError(
                    f"Invalid governance candidate for {issuer_code}/{metric}: {exc}"
                ) from exc
            candidates.append(candidate)

    return tuple(candidates)
