import type { InvestmentThesis, ThesisPrediction } from "./types";

export interface LedgerMetrics {
  activeTheses: number;
  underReview: number;
  invalidatedAndClosed: number;
  pendingPredictions: number;
  evaluatedPredictions: number;
  hitRate: number | null;
  sampleSize: number;
  supportingEvidence: number;
  contradictingEvidence: number;
  processQuality: "Separate from outcome" | "Not yet scored";
}

export function calculateLedgerMetrics(theses: readonly InvestmentThesis[]): LedgerMetrics {
  const predictions = theses.flatMap((thesis) => thesis.predictions);
  const evidence = theses.flatMap((thesis) => thesis.evidence);
  const evaluated = predictions.filter(
    (prediction) =>
      prediction.outcome !== "Pending" &&
      prediction.outcome !== "Unresolved",
  );
  const hits = evaluated.filter(
    (prediction) =>
      prediction.outcome === "Confirmed" ||
      prediction.outcome === "Partially Confirmed",
  ).length;
  const pending = predictions.filter(
    (prediction) =>
      prediction.outcome === "Pending" ||
      prediction.outcome === "Unresolved",
  ).length;

  return {
    activeTheses: theses.filter((thesis) => thesis.status === "Active").length,
    underReview: theses.filter((thesis) => thesis.status === "Under Review").length,
    invalidatedAndClosed: theses.filter(
      (thesis) => thesis.status === "Invalidated" || thesis.status === "Closed",
    ).length,
    pendingPredictions: pending,
    evaluatedPredictions: evaluated.length,
    hitRate: evaluated.length === 0 ? null : hits / evaluated.length,
    sampleSize: evaluated.length,
    supportingEvidence: evidence.filter((item) => item.classification === "Supporting").length,
    contradictingEvidence: evidence.filter((item) => item.classification === "Contradicting").length,
    processQuality: "Separate from outcome",
  };
}

export function canRevisePrediction(prediction: ThesisPrediction, actor: string): boolean {
  return prediction.author.trim().toLowerCase() === actor.trim().toLowerCase();
}
