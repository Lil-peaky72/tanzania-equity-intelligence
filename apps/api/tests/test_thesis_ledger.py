from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.domains.governance.thesis import (
    EvidenceClassification,
    EvidenceReliability,
    LedgerPermissionError,
    PredictionDirection,
    PredictionOutcome,
    ResearchPrediction,
    ResearchThesis,
    ThesisDecisionType,
    ThesisEvidence,
    ThesisStatus,
)
from app.domains.governance.thesis_ledger import (
    evaluate_prediction,
    prediction_accountability,
    record_decision,
    revise_prediction,
    revise_thesis,
)


NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)


def make_thesis() -> ResearchThesis:
    return ResearchThesis(
        company_id="TBL",
        instrument="DSE:TBL",
        currency="TZS",
        title="Synthetic brewery thesis",
        bull_case="Synthetic sample bull case.",
        bear_case="Synthetic sample bear case.",
        rationale="Synthetic sample rationale.",
        horizon="Next financial year",
        key_assumptions=("Synthetic assumption.",),
        risks_and_catalysts=("Synthetic risk.",),
        status=ThesisStatus.ACTIVE,
        author_id="analyst-01",
        created_at=NOW,
        updated_at=NOW,
    )


def make_evidence(thesis: ResearchThesis) -> ThesisEvidence:
    return ThesisEvidence(
        thesis_id=thesis.id,
        description="Synthetic evidence item.",
        source_name="Synthetic source",
        source_reference="Synthetic document, page 1",
        publication_date=date(2026, 1, 1),
        retrieved_at=NOW,
        observation_date=date(2025, 12, 31),
        classification=EvidenceClassification.SUPPORTING,
        reliability=EvidenceReliability.UNVERIFIED,
        metric_reference="Synthetic revenue observation",
        analyst_commentary="Synthetic commentary.",
        added_by="analyst-01",
        added_at=NOW,
    )


def make_prediction(thesis: ResearchThesis) -> ResearchPrediction:
    return ResearchPrediction(
        thesis_id=thesis.id,
        statement="Synthetic revenue growth exceeds 10 percent.",
        metric="Revenue growth",
        unit="percent",
        currency="TZS",
        baseline_value=Decimal("100"),
        target_value=Decimal("110"),
        direction=PredictionDirection.ABOVE,
        evaluation_date=date(2026, 12, 31),
        evidence_ids=(),
        author_id="analyst-01",
        registered_at=NOW,
    )


def test_thesis_requires_distinct_timestamps_and_no_naive_values() -> None:
    thesis = make_thesis()
    assert thesis.status is ThesisStatus.ACTIVE
    with pytest.raises(ValidationError, match="timezone"):
        ResearchThesis(
            company_id="TBL",
            instrument="DSE:TBL",
            currency="TZS",
            title="Synthetic thesis",
            bull_case="Bull.",
            bear_case="Bear.",
            rationale="Rationale.",
            horizon="1 year",
            key_assumptions=("Assumption.",),
            risks_and_catalysts=("Risk.",),
            author_id="analyst-01",
            created_at=datetime(2026, 12, 7, 12, 0),
            updated_at=NOW,
        )


def test_evidence_requires_url_or_reference_and_source_dates() -> None:
    thesis = make_thesis()
    with pytest.raises(ValidationError, match="URL or document"):
        ThesisEvidence(
            thesis_id=thesis.id,
            description="Synthetic evidence.",
            source_name="Synthetic source",
            publication_date=date(2026, 12, 8),
            retrieved_at=NOW,
            classification=EvidenceClassification.NEUTRAL,
            analyst_commentary="Synthetic commentary.",
            added_by="analyst-01",
            added_at=NOW,
        )


def test_prediction_cannot_be_silently_mutated() -> None:
    thesis = make_thesis()
    prediction = make_prediction(thesis)
    with pytest.raises(ValidationError):
        prediction.target_value = Decimal("120")


def test_prediction_revision_preserves_original_and_requires_author() -> None:
    thesis = make_thesis()
    prediction = make_prediction(thesis)
    replacement = prediction.model_copy(
        update={
            "id": uuid4(),
            "target_value": Decimal("112"),
            "registered_at": NOW,
        }
    )
    revision = revise_prediction(
        prediction,
        replacement,
        actor_id="analyst-01",
        changed_at=NOW,
        reason="Synthetic threshold update.",
        revision_number=1,
    )
    assert revision.prediction_id == prediction.id
    assert revision.replacement_prediction.target_value == Decimal("112")
    assert prediction.target_value == Decimal("110")

    with pytest.raises(LedgerPermissionError, match="Only the prediction author"):
        revise_prediction(
            prediction,
            replacement,
            actor_id="analyst-02",
            changed_at=NOW,
            reason="Unauthorized.",
            revision_number=1,
        )


def test_prediction_cannot_be_evaluated_before_evaluation_date() -> None:
    thesis = make_thesis()
    prediction = make_prediction(thesis)
    with pytest.raises(LedgerPermissionError, match="before"):
        evaluate_prediction(
            prediction,
            actor_id="analyst-01",
            outcome=PredictionOutcome.CONFIRMED,
            outcome_value=Decimal("115"),
            evaluated_at=datetime(2026, 12, 1, tzinfo=UTC),
            commentary="Synthetic result.",
        )


def test_prediction_outcome_does_not_rewrite_original_object() -> None:
    thesis = make_thesis()
    prediction = make_prediction(thesis)
    evaluated = evaluate_prediction(
        prediction,
        actor_id="analyst-01",
        outcome=PredictionOutcome.CONFIRMED,
        outcome_value=Decimal("115"),
        evaluated_at=datetime(2027, 1, 2, tzinfo=UTC),
        commentary="Synthetic confirmed outcome.",
    )
    assert prediction.outcome is PredictionOutcome.PENDING
    assert evaluated.outcome is PredictionOutcome.CONFIRMED
    with pytest.raises(LedgerPermissionError, match="already been registered"):
        evaluate_prediction(
            evaluated,
            actor_id="analyst-01",
            outcome=PredictionOutcome.REJECTED,
            outcome_value=Decimal("90"),
            evaluated_at=datetime(2027, 1, 3, tzinfo=UTC),
            commentary="Attempted overwrite.",
        )


def test_decision_requires_author_and_evidence_references() -> None:
    thesis = make_thesis()
    evidence = make_evidence(thesis)
    decision = record_decision(
        thesis,
        actor_id="analyst-01",
        decided_at=NOW,
        decision=ThesisDecisionType.MAINTAIN,
        explanation="Evidence remains consistent with the original rationale.",
        evidence_ids=(evidence.id,),
    )
    assert decision.thesis_id == thesis.id
    with pytest.raises(LedgerPermissionError, match="supporting evidence"):
        record_decision(
            thesis,
            actor_id="analyst-01",
            decided_at=NOW,
            decision=ThesisDecisionType.WEAKEN,
            explanation="Synthetic explanation.",
            evidence_ids=(),
        )


def test_thesis_revision_is_author_only_and_accountability_reports_sample_size() -> None:
    thesis = make_thesis()
    revision = revise_thesis(
        thesis,
        actor_id="analyst-01",
        changed_at=NOW,
        change_summary="Synthetic first revision.",
        revision_number=1,
    )
    assert revision.thesis_snapshot == thesis
    with pytest.raises(LedgerPermissionError, match="Only the thesis author"):
        revise_thesis(
            thesis,
            actor_id="analyst-02",
            changed_at=NOW,
            change_summary="Unauthorized.",
            revision_number=1,
        )

    prediction = make_prediction(thesis)
    confirmed = evaluate_prediction(
        prediction,
        actor_id="analyst-01",
        outcome=PredictionOutcome.CONFIRMED,
        outcome_value=Decimal("115"),
        evaluated_at=datetime(2027, 1, 2, tzinfo=UTC),
        commentary="Synthetic.",
    )
    account = prediction_accountability((prediction, confirmed))
    assert account["sample_size"] == 1
    assert account["hits"] == 1
