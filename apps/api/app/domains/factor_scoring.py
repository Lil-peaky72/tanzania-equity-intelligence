"""Point-in-time cross-sectional ranking of explicitly supplied issuer factors.

This module ranks one metric across an explicitly supplied universe. It does
not calculate factor inputs, fetch market data, authenticate approval, or
claim predictive power. Callers must supply a survivorship-aware universe and
approved, point-in-time observations.
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Sequence

from .quantitative_finance.cost_of_capital import (
    CalculationInputError,
    _finite_decimal,
)

METHOD_VERSION = "1.0.0"
_ZERO = Decimal("0")
_ONE = Decimal("1")


class FactorDirection(StrEnum):
    """Whether a larger raw metric is considered more desirable."""

    HIGHER_IS_BETTER = "higher_is_better"
    LOWER_IS_BETTER = "lower_is_better"


@dataclass(frozen=True, slots=True)
class FactorDefinition:
    """Explicit ranking policy for one factor metric."""

    factor_code: str
    direction: FactorDirection
    minimum_coverage: Decimal = Decimal("0.5")
    minimum_scored_issuers: int = 2
    max_observation_age_days: int | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.factor_code, str)
            or not self.factor_code.strip()
            or self.factor_code.strip() != self.factor_code
        ):
            raise CalculationInputError("factor_code must be a non-empty trimmed string.")
        if not isinstance(self.direction, FactorDirection):
            raise CalculationInputError("direction must be a FactorDirection.")
        coverage = _finite_decimal("minimum_coverage", self.minimum_coverage)
        if not _ZERO < coverage <= _ONE:
            raise CalculationInputError("minimum_coverage must be greater than 0 and at most 1.")
        if (
            isinstance(self.minimum_scored_issuers, bool)
            or not isinstance(self.minimum_scored_issuers, int)
            or self.minimum_scored_issuers < 2
        ):
            raise CalculationInputError("minimum_scored_issuers must be an integer of at least 2.")
        if self.max_observation_age_days is not None and (
            isinstance(self.max_observation_age_days, bool)
            or not isinstance(self.max_observation_age_days, int)
            or self.max_observation_age_days < 0
        ):
            raise CalculationInputError("max_observation_age_days must be a non-negative integer.")


@dataclass(frozen=True, slots=True)
class FactorObservation:
    """One issuer's metric, or an explicit reason that the metric is missing."""

    issuer_code: str
    factor_code: str
    value: Decimal | None
    observation_date: date | None = None
    available_at: datetime | None = None
    source_reference: str | None = None
    missing_reason: str | None = None

    def __post_init__(self) -> None:
        for field_name in ("issuer_code", "factor_code"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip() or value.strip() != value:
                raise CalculationInputError(f"{field_name} must be a non-empty trimmed string.")
        if self.value is None:
            if not isinstance(self.missing_reason, str) or not self.missing_reason.strip():
                raise CalculationInputError("A missing factor value requires missing_reason.")
            if any(value is not None for value in (
                self.observation_date, self.available_at, self.source_reference
            )):
                raise CalculationInputError(
                    "Missing factor values cannot carry observation or source metadata."
                )
            return

        _finite_decimal("value", self.value)
        if self.missing_reason is not None:
            raise CalculationInputError("missing_reason must be absent when a value is supplied.")
        if (
            not isinstance(self.observation_date, date)
            or isinstance(self.observation_date, datetime)
        ):
            raise CalculationInputError("A reported factor value requires observation_date.")
        if not isinstance(self.available_at, datetime):
            raise CalculationInputError("A reported factor value requires available_at.")
        if self.available_at.tzinfo is None or self.available_at.utcoffset() is None:
            raise CalculationInputError("available_at must include a timezone.")
        if (
            not isinstance(self.source_reference, str)
            or not self.source_reference.strip()
        ):
            raise CalculationInputError("A reported factor value requires source_reference.")


@dataclass(frozen=True, slots=True)
class FactorIssuerScore:
    issuer_code: str
    raw_value: Decimal
    average_rank: Decimal
    percentile_score: Decimal
    observation_date: date
    available_at: datetime
    source_reference: str


@dataclass(frozen=True, slots=True)
class FactorCrossSectionResult:
    factor_code: str
    as_of: datetime
    universe_count: int
    scored_issuer_count: int
    coverage_ratio: Decimal
    scores: tuple[FactorIssuerScore, ...]
    missing_issuer_reasons: tuple[tuple[str, str], ...]
    method_version: str = METHOD_VERSION


def score_factor_cross_section(
    *,
    universe: Sequence[str],
    observations: Sequence[FactorObservation],
    definition: FactorDefinition,
    as_of: datetime,
) -> FactorCrossSectionResult:
    """Rank a single factor across an explicit point-in-time issuer universe.

    Percentile scores range from 0 to 1. Ties receive their average rank.
    Scores are oriented so 1 is most desirable under the supplied definition.
    Missing values must be explicit; duplicate, future-dated, unavailable-at-
    the-time, or stale observations fail closed rather than being silently used.
    """
    if not isinstance(definition, FactorDefinition):
        raise CalculationInputError("definition must be a FactorDefinition.")
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise CalculationInputError("as_of must be a timezone-aware datetime.")
    if isinstance(universe, (str, bytes)) or not universe:
        raise CalculationInputError("universe must contain issuer codes.")
    members = tuple(universe)
    if any(
        not isinstance(code, str) or not code.strip() or code.strip() != code
        for code in members
    ):
        raise CalculationInputError("Universe issuer codes must be non-empty trimmed strings.")
    if len(set(members)) != len(members):
        raise CalculationInputError("Universe issuer codes must be unique.")
    if len(members) < definition.minimum_scored_issuers:
        raise CalculationInputError("Universe is smaller than minimum_scored_issuers.")

    by_issuer: dict[str, FactorObservation] = {}
    member_set = set(members)
    for item in observations:
        if not isinstance(item, FactorObservation):
            raise CalculationInputError("observations must contain FactorObservation values.")
        if item.issuer_code not in member_set:
            raise CalculationInputError(
                f"Observation issuer {item.issuer_code} is outside the supplied universe."
            )
        if item.factor_code != definition.factor_code:
            raise CalculationInputError("All observations must match the selected factor_code.")
        if item.issuer_code in by_issuer:
            raise CalculationInputError(
                f"Duplicate factor observation for issuer {item.issuer_code}."
            )
        if item.value is not None:
            if item.observation_date > as_of.date():
                raise CalculationInputError(
                    f"Future observation date for issuer {item.issuer_code}."
                )
            if item.available_at > as_of:
                raise CalculationInputError(
                    f"Factor value for issuer {item.issuer_code} was unavailable at as_of."
                )
            if item.available_at.date() < item.observation_date:
                raise CalculationInputError(
                    f"Availability predates the observation for issuer {item.issuer_code}."
                )
            age_days = (as_of.date() - item.observation_date).days
            if (
                definition.max_observation_age_days is not None
                and age_days > definition.max_observation_age_days
            ):
                raise CalculationInputError(
                    f"Stale factor observation for issuer {item.issuer_code}: "
                    f"{age_days} days exceeds the configured limit."
                )
        by_issuer[item.issuer_code] = item

    missing_records = set(members) - set(by_issuer)
    if missing_records:
        raise CalculationInputError(
            "Every universe member requires an explicit value or missing reason; "
            f"missing records: {', '.join(sorted(missing_records))}."
        )

    valid = [by_issuer[code] for code in members if by_issuer[code].value is not None]
    coverage = Decimal(len(valid)) / Decimal(len(members))
    if len(valid) < definition.minimum_scored_issuers:
        raise CalculationInputError("Insufficient non-missing observations to rank the factor.")
    if coverage < definition.minimum_coverage:
        raise CalculationInputError(
            "Factor coverage is below the configured minimum_coverage."
        )

    ordered = sorted(valid, key=lambda item: (item.value, item.issuer_code))
    ranks: dict[str, Decimal] = {}
    index = 0
    while index < len(ordered):
        end = index + 1
        while end < len(ordered) and ordered[end].value == ordered[index].value:
            end += 1
        average_rank = (Decimal(index + 1) + Decimal(end)) / Decimal("2")
        for tied in ordered[index:end]:
            ranks[tied.issuer_code] = average_rank
        index = end

    scores: list[FactorIssuerScore] = []
    denominator = Decimal(len(valid) - 1)
    for item in valid:
        percentile = (ranks[item.issuer_code] - _ONE) / denominator
        if definition.direction is FactorDirection.LOWER_IS_BETTER:
            percentile = _ONE - percentile
        scores.append(FactorIssuerScore(
            issuer_code=item.issuer_code,
            raw_value=item.value,
            average_rank=ranks[item.issuer_code],
            percentile_score=percentile,
            observation_date=item.observation_date,
            available_at=item.available_at,
            source_reference=item.source_reference.strip(),
        ))
    scores.sort(key=lambda item: (-item.percentile_score, item.issuer_code))

    missing_reasons = tuple(sorted(
        (code, by_issuer[code].missing_reason)
        for code in members
        if by_issuer[code].value is None
    ))
    return FactorCrossSectionResult(
        factor_code=definition.factor_code,
        as_of=as_of,
        universe_count=len(members),
        scored_issuer_count=len(valid),
        coverage_ratio=coverage,
        scores=tuple(scores),
        missing_issuer_reasons=missing_reasons,
    )
