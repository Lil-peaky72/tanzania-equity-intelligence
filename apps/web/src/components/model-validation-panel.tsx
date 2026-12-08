import { AlertCircle, CheckCircle2, ShieldAlert } from "lucide-react";
import "./model-validation-panel.css";

export type ModelValidationStatus = "passed" | "warning" | "failed";
export type ModelValidationIssue = {
  code: string;
  severity: "info" | "warning" | "error";
  message: string;
  affected_inputs: string[];
};
export type ModelValidationReport = {
  model_name: string;
  status: ModelValidationStatus;
  ruleset_version: string;
  checks_passed: number;
  checks_warned: number;
  checks_failed: number;
  issues: ModelValidationIssue[];
};

const statusLabels: Record<ModelValidationStatus, string> = {
  passed: "Validation passed",
  warning: "Analyst review recommended",
  failed: "Reconciliation failed",
};

export function ModelValidationPanel({
  report,
}: {
  report?: ModelValidationReport | null;
}) {
  if (!report) return null;
  const Icon = report.status === "passed"
    ? CheckCircle2
    : report.status === "warning"
      ? AlertCircle
      : ShieldAlert;

  return (
    <section className={`model-validation-panel status-${report.status}`} aria-label={`${report.model_name} validation report`}>
      <header className="model-validation-heading">
        <div className="model-validation-title">
          <Icon size={19} aria-hidden="true" />
          <div>
            <strong>{report.model_name} · {statusLabels[report.status]}</strong>
            <span>Ruleset {report.ruleset_version}</span>
          </div>
        </div>
        <div className="model-validation-counts" aria-label="Validation check counts">
          <span>{report.checks_passed} passed</span>
          <span>{report.checks_warned} warnings</span>
          <span>{report.checks_failed} failed</span>
        </div>
      </header>
      {report.issues.length > 0 && (
        <ul className="model-validation-issues">
          {report.issues.map((issue) => (
            <li key={issue.code} className={`severity-${issue.severity}`}>
              <span>{issue.message}</span>
              {issue.affected_inputs.length > 0 && (
                <small>Inputs: {issue.affected_inputs.join(", ")}</small>
              )}
            </li>
          ))}
        </ul>
      )}
      <p className="model-validation-footnote">
        Mathematical and structural checks only. This report does not verify source documents, market data or analyst assumptions.
      </p>
    </section>
  );
}
