"use client";

import { useState, type FormEvent } from "react";
import { Check, ChevronDown, ChevronUp, PencilLine } from "lucide-react";
import type {
  FinancialStatement,
  IssuerReport,
  IssuerReportLine,
  ManualCorrection,
  ValidationIssue,
} from "../types";

interface StatementReviewProps {
  report: IssuerReport;
  corrections: Readonly<Record<string, ManualCorrection>>;
  issues: readonly ValidationIssue[];
  onSaveCorrection: (lineId: string, correction: ManualCorrection) => void;
}

function formatValue(value: number | null, currency: string) {
  if (value === null) return "Not recorded";
  return `${currency} ${new Intl.NumberFormat("en-TZ", {
    maximumFractionDigits: 2,
  }).format(value)}`;
}

function CorrectionForm({
  line,
  currency,
  unit,
  correction,
  onSave,
}: {
  line: IssuerReportLine;
  currency: string;
  unit: string;
  correction: ManualCorrection | undefined;
  onSave: (value: ManualCorrection) => void;
}) {
  const [value, setValue] = useState(() => {
    const currentValue = correction ? correction.value : line.extractedValue;
    return currentValue === null ? "" : String(currentValue);
  });
  const [reason, setReason] = useState(
    () => correction?.reason ?? "",
  );
  const [inputError, setInputError] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedValue = value.trim();
    const parsedValue = trimmedValue === "" ? null : Number(trimmedValue);

    if (trimmedValue !== "" && !Number.isFinite(parsedValue)) {
      setInputError("Enter a valid number or leave the value blank and explain why it is missing.");
      return;
    }
    if (!reason.trim()) {
      setInputError("Add a reason before saving a local correction.");
      return;
    }

    setInputError("");
    onSave({ value: parsedValue, reason: reason.trim() });
  }

  return (
    <form className="correction-form" onSubmit={handleSubmit}>
      <div className="correction-preservation">
        <span><strong>Source-reported:</strong> {formatValue(line.reportedValue, currency)}</span>
        <span><strong>Original extraction:</strong> {formatValue(line.extractedValue, currency)}</span>
        <span className="preservation-note">Both original values remain unchanged.</span>
      </div>
      <div className="correction-fields">
        <label>
          Corrected value <span className="field-optional">optional · {unit}</span>
          <input
            type="number"
            step="any"
            value={value}
            onChange={(event) => setValue(event.target.value)}
            aria-describedby={`correction-help-${line.id}`}
          />
          <small id={`correction-help-${line.id}`}>
            Leave blank only when the figure is missing; enter 0 when the reported value is zero.
          </small>
        </label>
        <label>
          Correction or missing-value explanation
          <textarea
            required
            rows={2}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            placeholder="Describe the source check or why the value is unavailable."
          />
        </label>
      </div>
      {inputError ? <p className="form-error" role="alert">{inputError}</p> : null}
      <div className="correction-actions">
        <span>Saved in memory for this page only · not approved</span>
        <button className="button button-primary" type="submit">
          <Check size={14} aria-hidden="true" />
          Save local correction
        </button>
      </div>
    </form>
  );
}

function issueClassName(issue: ValidationIssue) {
  return `validation-chip validation-${issue.severity}`;
}

export function StatementReview({
  report,
  corrections,
  issues,
  onSaveCorrection,
}: StatementReviewProps) {
  const [activeKind, setActiveKind] = useState(report.statements[0]?.kind);
  const [expandedLine, setExpandedLine] = useState<string | null>(null);
  const activeStatement =
    report.statements.find((statement) => statement.kind === activeKind) ??
    report.statements[0];

  if (!activeStatement) return null;

  return (
    <section className="report-panel statement-panel" aria-labelledby="statement-title">
      <div className="panel-heading statement-panel-heading">
        <div>
          <span className="report-eyebrow">FINANCIAL STATEMENTS</span>
          <h2 id="statement-title">Extraction review</h2>
        </div>
        <span className="table-units">{report.currency} · {report.unit}</span>
      </div>
      <div className="statement-selector" aria-label="Select financial statement">
        {report.statements.map((statement: FinancialStatement) => (
          <button
            key={statement.kind}
            type="button"
            className={statement.kind === activeStatement.kind ? "statement-option selected" : "statement-option"}
            aria-pressed={statement.kind === activeStatement.kind}
            onClick={() => setActiveKind(statement.kind)}
          >
            {statement.label}
          </button>
        ))}
      </div>
      <p className="statement-context">
        {activeStatement.label} · {report.periodLabel}. Reported figures and extraction
        candidates are kept separately; corrections are drafts until reviewed.
      </p>
      <div
        className="table-scroll"
        role="region"
        aria-label="Scrollable financial statement table"
        tabIndex={0}
      >
        <table className="extraction-table">
          <caption className="visually-hidden">
            {activeStatement.label} figures for {report.issuerName}, {report.periodLabel}
          </caption>
          <thead>
            <tr>
              <th scope="col">Statement line</th>
              <th scope="col" className="numeric-heading">Reported in source</th>
              <th scope="col" className="numeric-heading">Extracted candidate</th>
              <th scope="col" className="numeric-heading">Corrected draft</th>
              <th scope="col">Validation</th>
              <th scope="col">Source evidence</th>
              <th scope="col"><span className="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            {activeStatement.rows.map((line) => {
              const correction = corrections[line.id];
              const lineIssues = issues.filter((issue) =>
                issue.id.startsWith(`${line.id}-`),
              );
              const expanded = expandedLine === line.id;

              return (
                <FragmentRow
                  key={line.id}
                  line={line}
                  report={report}
                  correction={correction}
                  issues={lineIssues}
                  expanded={expanded}
                  onToggle={() => setExpandedLine(expanded ? null : line.id)}
                  onSave={(value) => onSaveCorrection(line.id, value)}
                />
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="table-legend" aria-label="Value state legend">
        <span><i className="legend-dot source-dot" /> Reported figure</span>
        <span><i className="legend-dot extraction-dot" /> Extracted candidate</span>
        <span><i className="legend-dot correction-dot" /> Local correction draft</span>
      </div>
    </section>
  );
}

function FragmentRow({
  line,
  report,
  correction,
  issues,
  expanded,
  onToggle,
  onSave,
}: {
  line: IssuerReportLine;
  report: IssuerReport;
  correction: ManualCorrection | undefined;
  issues: readonly ValidationIssue[];
  expanded: boolean;
  onToggle: () => void;
  onSave: (correction: ManualCorrection) => void;
}) {
  return (
    <>
      <tr className={expanded ? "extraction-row expanded" : "extraction-row"}>
        <th scope="row" className="line-label">{line.label}</th>
        <td className="numeric-cell">
          <span className="number-main">{formatValue(line.reportedValue, report.currency)}</span>
          {line.reportedValue === null && line.missingValueReason ? (
            <span className="number-note">{line.missingValueReason}</span>
          ) : null}
          {line.reportedValue === null && !line.missingValueReason ? (
            <span className="number-note">Source explanation not recorded</span>
          ) : null}
        </td>
        <td className="numeric-cell">
          <span className="number-main">{formatValue(line.extractedValue, report.currency)}</span>
          <span className="number-note">Original extraction retained</span>
        </td>
        <td className="numeric-cell">
          {correction ? (
            <>
              <span className="number-main corrected-number">
                {formatValue(correction.value, report.currency)}
              </span>
              <span className="number-note">Draft · not approved</span>
            </>
          ) : (
            <span className="not-entered">—</span>
          )}
        </td>
        <td className="validation-cell">
          {issues.length ? (
            <ul className="inline-issues">
              {issues.map((issue) => (
                <li className={issueClassName(issue)} key={issue.id} title={issue.message}>
                  {issue.severity}
                </li>
              ))}
            </ul>
          ) : (
            <span className="no-issue">No flag</span>
          )}
        </td>
        <td className="evidence-cell">
          <span>{line.sourceReference}</span>
          <span className="number-note">{report.document.sourceReference}</span>
        </td>
        <td className="action-cell">
          <button
            type="button"
            className="icon-action"
            aria-label={`${expanded ? "Close" : "Correct"} ${line.label}`}
            aria-expanded={expanded}
            aria-controls={expanded ? `correction-${line.id}` : undefined}
            onClick={onToggle}
          >
            {expanded ? <ChevronUp size={15} /> : correction ? <PencilLine size={15} /> : <ChevronDown size={15} />}
          </button>
        </td>
      </tr>
      {expanded ? (
        <tr className="correction-row">
          <td colSpan={7}>
            <div id={`correction-${line.id}`} className="correction-editor">
              <div className="correction-editor-heading">
                <strong>Review or correct {line.label}</strong>
                <span>Source: {report.document.name} · {line.sourceReference}</span>
              </div>
              <CorrectionForm
                line={line}
                currency={report.currency}
                unit={report.unit}
                correction={correction}
                onSave={onSave}
              />
            </div>
          </td>
        </tr>
      ) : null}
    </>
  );
}
