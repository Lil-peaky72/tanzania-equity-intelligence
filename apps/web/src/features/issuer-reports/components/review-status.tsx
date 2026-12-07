import { AlertCircle, CheckCircle2, Clock3, ShieldAlert } from "lucide-react";
import type { IssuerReport, ValidationIssue } from "../types";

interface ReviewStatusProps {
  report: IssuerReport;
  issues: readonly ValidationIssue[];
}

const statusLabels = {
  pending: "Pending review",
  validated: "Validated · awaiting review",
  approved: "Approved",
  rejected: "Rejected",
} as const;

export function ReviewStatus({ report, issues }: ReviewStatusProps) {
  const counts = {
    error: issues.filter((issue) => issue.severity === "error").length,
    warning: issues.filter((issue) => issue.severity === "warning").length,
    info: issues.filter((issue) => issue.severity === "info").length,
  };

  return (
    <section className="report-panel review-panel" aria-labelledby="review-title">
      <div className="panel-heading">
        <div>
          <span className="report-eyebrow">REVIEW WORKFLOW</span>
          <h2 id="review-title">Reviewer status</h2>
        </div>
        <ShieldAlert aria-hidden="true" size={19} />
      </div>
      <div className="review-state">
        <span className="status-icon"><Clock3 size={17} aria-hidden="true" /></span>
        <div>
          <strong>{statusLabels[report.reviewStatus]}</strong>
          <span>Validation results do not approve observations.</span>
        </div>
      </div>
      <dl className="review-details">
        <div>
          <dt>Assigned reviewer</dt>
          <dd>{report.reviewer.assignedTo ?? "Not assigned"}</dd>
        </div>
        <div>
          <dt>Last review action</dt>
          <dd>{report.reviewer.lastReviewedAt ?? "No review recorded"}</dd>
        </div>
        <div>
          <dt>Approved observations</dt>
          <dd>0 · none in this demonstration</dd>
        </div>
      </dl>
      <div className="validation-summary" aria-label="Validation issue summary">
        <strong><CheckCircle2 size={15} aria-hidden="true" /> Validation checks</strong>
        <div className="issue-counts" aria-live="polite" aria-atomic="true">
          <span className={counts.error ? "issue-count error-count" : "issue-count"}>
            <AlertCircle size={13} aria-hidden="true" /> {counts.error} errors
          </span>
          <span className={counts.warning ? "issue-count warning-count" : "issue-count"}>
            <AlertCircle size={13} aria-hidden="true" /> {counts.warning} warnings
          </span>
          <span className="issue-count info-count">{counts.info} informational</span>
        </div>
        {issues.length ? (
          <ul className="validation-list">
            {issues.map((issue) => (
              <li className={`validation-list-item ${issue.severity}`} key={issue.id}>
                <span>{issue.severity}</span>
                <p>{issue.message}</p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="validation-clear">No current flags. Human review is still required.</p>
        )}
      </div>
      <p className="review-boundary">
        Reviewer identity, approval and persistence are not connected in this demo.
        No value is automatically approved.
      </p>
    </section>
  );
}
