export type ReportKind = "annual" | "interim";
export type ReviewStatus = "pending" | "validated" | "approved" | "rejected";
export type StatementKind = "income" | "position" | "cash-flow";
export type ValidationSeverity = "error" | "warning" | "info";

export interface IssuerReportLine {
  id: string;
  label: string;
  reportedValue: number | null;
  extractedValue: number | null;
  missingValueReason: string | null;
  sourceReference: string;
}

export interface FinancialStatement {
  kind: StatementKind;
  label: string;
  rows: IssuerReportLine[];
}

export interface IssuerReport {
  id: string;
  issuerId: string;
  issuerName: string;
  periodLabel: string;
  periodType: ReportKind;
  currency: "TZS";
  unit: "TZS millions";
  reviewStatus: ReviewStatus;
  document: {
    name: string;
    sourceOrganization: string;
    publicationDate: string;
    sourceReference: string;
    pageCount: number;
    storageState: "demo-only";
  };
  reviewer: {
    assignedTo: string | null;
    lastReviewedAt: string | null;
  };
  statements: FinancialStatement[];
}

export interface ManualCorrection {
  value: number | null;
  reason: string;
}

export interface ValidationIssue {
  id: string;
  severity: ValidationSeverity;
  message: string;
}

export interface IssuerReportWorkspaceAdapter {
  listReports(): readonly IssuerReport[];
}
