import type {
  IssuerReport,
  ManualCorrection,
  ValidationIssue,
} from "./types";

export function getValidationIssues(
  report: IssuerReport,
  corrections: Readonly<Record<string, ManualCorrection>>,
): ValidationIssue[] {
  const issues: ValidationIssue[] = [];

  for (const statement of report.statements) {
    for (const line of statement.rows) {
      if (
        line.reportedValue !== null &&
        line.extractedValue !== null &&
        line.reportedValue !== line.extractedValue
      ) {
        issues.push({
          id: `${line.id}-extraction-mismatch`,
          severity: "warning",
          message: "Extracted candidate differs from the figure shown in the source.",
        });
      }

      const correction = corrections[line.id];
      if (correction) {
        if (correction.value === null && !correction.reason.trim()) {
          issues.push({
            id: `${line.id}-missing-explanation`,
            severity: "error",
            message: "A missing-value explanation is required.",
          });
        } else if (correction.value === null) {
          issues.push({
            id: `${line.id}-documented-missing-value`,
            severity: "info",
            message: "Missing value has a local explanation; reviewer confirmation is still pending.",
          });
        }
      } else if (line.extractedValue === null && !line.missingValueReason) {
        issues.push({
          id: `${line.id}-missing-explanation`,
          severity: "error",
          message: "A missing-value explanation is required.",
        });
      } else if (line.extractedValue === null) {
        issues.push({
          id: `${line.id}-documented-missing-value`,
          severity: "info",
          message: "Source does not provide a numeric value; the explanation is retained.",
        });
      }
    }
  }

  return issues;
}
