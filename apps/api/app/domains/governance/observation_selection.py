"""Deterministic point-in-time selection of approved issuer observations.

The selector only accepts immutable lineage bundles assembled by the governance
domain. It does not authenticate or load those bundles: callers must retrieve
them from a trusted server-side repository, never trust request-body objects.
"""
from collections.abc import Iterable, Sequence
from datetime import datetime

from .valuation_lineage import ApprovedObservationLineage


class ObservationSelectionError(ValueError):
    """Raised when point-in-time observations cannot be selected safely."""


def select_point_in_time_observations(
    lineages: Iterable[ApprovedObservationLineage],
    *,
    issuer_code: str,
    concept_codes: Sequence[str],
    as_of: datetime,
) -> tuple[ApprovedObservationLineage, ...]:
    """Select the latest eligible period for each concept as known at valuation time.

    Eligibility requires the observation period to have ended, its source to
    have been retrieved, validation to have completed, and final approval to
    have occurred no later than the valuation timestamp. A source publication
    date after the valuation date is also excluded. Ambiguous latest-period
    candidates fail closed instead of being chosen arbitrarily.

    Results are returned in concept-code order for deterministic downstream
    calculations. Missing concepts are omitted; callers can compare requested
    and returned concept codes when completeness is mandatory.
    """
    if not issuer_code or not issuer_code.strip():
        raise ObservationSelectionError("issuer_code is required.")
    if not concept_codes:
        raise ObservationSelectionError("At least one concept_code is required.")
    if any(not code or not code.strip() for code in concept_codes):
        raise ObservationSelectionError("concept_codes must be non-empty strings.")
    if len(set(concept_codes)) != len(concept_codes):
        raise ObservationSelectionError("concept_codes must not contain duplicates.")
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ObservationSelectionError("as_of must include a timezone.")

    requested = set(concept_codes)
    valuation_date = as_of.date()
    eligible: dict[str, list[ApprovedObservationLineage]] = {
        code: [] for code in requested
    }

    for item in lineages:
        if item.issuer_code != issuer_code or item.concept_code not in requested:
            continue
        if item.period_end > valuation_date:
            continue
        if item.source_published_at is not None and item.source_published_at > valuation_date:
            continue
        if item.source_retrieved_at.tzinfo is None or item.source_retrieved_at > as_of:
            continue
        if item.validated_at.tzinfo is None or item.validated_at > as_of:
            continue
        if item.approved_at.tzinfo is None or item.approved_at > as_of:
            continue
        eligible[item.concept_code].append(item)

    selected: list[ApprovedObservationLineage] = []
    for concept_code in sorted(requested):
        candidates = eligible[concept_code]
        if not candidates:
            continue
        latest_period = max(item.period_end for item in candidates)
        latest = [item for item in candidates if item.period_end == latest_period]
        if len(latest) != 1:
            raise ObservationSelectionError(
                f"Ambiguous approved observations for {issuer_code}/{concept_code} "
                f"at period end {latest_period.isoformat()}."
            )
        selected.append(latest[0])

    return tuple(selected)
