from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from .thesis import (
    LedgerPermissionError,
    PredictionOutcome,
    PredictionRevision,
    ResearchPrediction,
    ResearchThesis,
    ThesisDecision,
    ThesisEvidence,
    ThesisRevision,
)


def revise_thesis(
    thesis: ResearchThesis,
    *,
    actor_id: str,
    changed_at: datetime,
    change_summary: str,
    revision_number: int,
) -> ThesisRevision:
    if actor_id != thesis.author_id:
        raise LedgerPermissionError("Only the thesis author may revise the thesis.")
    if revision_number < 1:
        raise LedgerPermissionError("Revision number must be positive.")
    return ThesisRevision(
        thesis_id=thesis.id,
        revision_number=revision_number,
        author_id=actor_id,
        changed_at=changed_at,
        change_summary=change_summary,
        thesis_snapshot=thesis,
    )


def add_thesis_evidence(
    thesis: ResearchThesis,
    evidence: ThesisEvidence,
    *,
    actor_id: str,
) -> ThesisEvidence:
    if evidence.thesis_id != thesis.id:
        raise LedgerPermissionError("Evidence belongs to a different thesis.")
    if evidence.added_by != actor_id:
        raise LedgerPermissionError("Evidence actor must match the submitting author.")
    return evidence


def revise_prediction(
    prediction: ResearchPrediction,
    replacement: ResearchPrediction,
    *,
    actor_id: str,
    changed_at: datetime,
    reason: str,
    revision_number: int,
) -> PredictionRevision:
    if actor_id != prediction.author_id:
        raise LedgerPermissionError("Only the prediction author may create a revision.")
    if replacement.author_id != actor_id:
        raise LedgerPermissionError("Replacement prediction must be registered by the same author.")
    if replacement.registered_at < prediction.registered_at:
        raise LedgerPermissionError("Replacement registration timestamp cannot precede the original.")
    if replacement.outcome is not PredictionOutcome.PENDING:
        raise LedgerPermissionError("A replacement prediction must start pending.")
    return PredictionRevision(
        prediction_id=prediction.id,
        revision_number=revision_number,
        author_id=actor_id,
        changed_at=changed_at,
        reason=reason,
        replacement_prediction=replacement,
    )


def evaluate_prediction(
    prediction: ResearchPrediction,
    *,
    actor_id: str,
    outcome: PredictionOutcome,
    outcome_value: Decimal,
    evaluated_at: datetime,
    commentary: str,
) -> ResearchPrediction:
    if prediction.author_id != actor_id:
        raise LedgerPermissionError("Only the prediction author may evaluate it.")
    if outcome is PredictionOutcome.PENDING:
        raise LedgerPermissionError("A final outcome is required.")
    if evaluated_at.date() < prediction.evaluation_date:
        raise LedgerPermissionError("An outcome cannot be evaluated before the registered evaluation date.")
    if not outcome_value.is_finite():
        raise LedgerPermissionError("Outcome value must be finite.")
    if prediction.outcome is not PredictionOutcome.PENDING:
        raise LedgerPermissionError("Prediction outcome has already been registered.")

    return prediction.model_copy(
        update={
            "outcome": outcome,
            "outcome_value": outcome_value,
            "outcome_evaluated_at": evaluated_at,
            "outcome_commentary": commentary,
        }
    )


def record_decision(
    thesis: ResearchThesis,
    *,
    actor_id: str,
    decided_at: datetime,
    decision: object,
    explanation: str,
    evidence_ids: tuple[UUID, ...],
) -> ThesisDecision:
    if actor_id != thesis.author_id:
        raise LedgerPermissionError("Only the thesis author may record a decision.")
    if not evidence_ids:
        raise LedgerPermissionError("A thesis decision requires supporting evidence references.")
    return ThesisDecision(
        thesis_id=thesis.id,
        decision=decision,
        decided_at=decided_at,
        explanation=explanation,
        evidence_ids=evidence_ids,
        actor_id=actor_id,
    )


def prediction_accountability(
    predictions: tuple[ResearchPrediction, ...] | list[ResearchPrediction],
) -> dict[str, int | float | None]:
    evaluated = [
        prediction
        for prediction in predictions
        if prediction.outcome is not PredictionOutcome.PENDING
        and prediction.outcome is not PredictionOutcome.UNRESOLVED
    ]
    hits = sum(
        prediction.outcome in (
            PredictionOutcome.CONFIRMED,
            PredictionOutcome.PARTIALLY_CONFIRMED,
        )
        for prediction in evaluated
    )
    return {
        "pending": sum(
            prediction.outcome is PredictionOutcome.PENDING
            or prediction.outcome is PredictionOutcome.UNRESOLVED
            for prediction in predictions
        ),
        "evaluated": len(evaluated),
        "hits": hits,
        "hit_rate": (hits / len(evaluated)) if evaluated else None,
        "sample_size": len(evaluated),
    }

