import type { LedgerDraft } from "./types";

export interface ValidationResult {
  valid: boolean;
  errors: string[];
}

export function validateThesisDraft(draft: LedgerDraft): ValidationResult {
  const errors: string[] = [];
  if (draft.companyId.trim().length < 1) errors.push("Company / issuer is required.");
  if (draft.instrument.trim().length < 2) errors.push("Instrument is required.");
  if (!/^[A-Z]{3}$/.test(draft.currency)) errors.push("Currency must be a three-letter ISO code.");
  if (draft.title.trim().length < 3) errors.push("Thesis title must contain at least 3 characters.");
  if (draft.bullCase.trim().length < 1) errors.push("Bull case is required.");
  if (draft.bearCase.trim().length < 1) errors.push("Bear case is required.");
  if (draft.rationale.trim().length < 1) errors.push("Investment rationale is required.");
  if (draft.horizon.trim().length < 2) errors.push("Expected investment horizon is required.");
  if (draft.author.trim().length < 1) errors.push("Author is required.");
  return { valid: errors.length === 0, errors };
}

export function validateEvidence(input: {
  description: string;
  sourceName: string;
  sourceUrl: string;
  sourceReference: string;
  classification: string;
  commentary: string;
}): ValidationResult {
  const errors: string[] = [];
  if (input.description.trim().length < 3) errors.push("Evidence description is required.");
  if (input.sourceName.trim().length < 2) errors.push("Source name is required.");
  if (!input.sourceUrl.trim() && !input.sourceReference.trim()) {
    errors.push("Provide a source URL or a document/reference locator.");
  }
  if (!input.classification) errors.push("Evidence classification is required.");
  if (input.commentary.trim().length < 1) errors.push("Analyst commentary is required.");
  if (input.sourceUrl.trim()) {
    try {
      const url = new URL(input.sourceUrl.trim());
      if (url.protocol !== "http:" && url.protocol !== "https:") {
        errors.push("Source URL must use HTTP or HTTPS.");
      }
    } catch {
      errors.push("Source URL is invalid.");
    }
  }
  return { valid: errors.length === 0, errors };
}

export function validatePrediction(input: {
  statement: string;
  metric: string;
  unit: string;
  targetValue: string;
  evaluationDate: string;
}): ValidationResult {
  const errors: string[] = [];
  if (input.statement.trim().length < 3) errors.push("Prediction statement is required.");
  if (input.metric.trim().length < 1) errors.push("Metric is required.");
  if (input.unit.trim().length < 1) errors.push("Unit is required.");
  if (input.targetValue.trim() && !Number.isFinite(Number(input.targetValue))) {
    errors.push("Target value must be finite.");
  }
  if (!input.targetValue.trim()) errors.push("Target or threshold is required.");
  if (!input.evaluationDate) errors.push("Evaluation date is required.");
  return { valid: errors.length === 0, errors };
}
