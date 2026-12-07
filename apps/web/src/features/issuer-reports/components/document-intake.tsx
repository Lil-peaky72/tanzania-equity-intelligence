"use client";

import { useState, type FormEvent } from "react";
import { FileUp, Info } from "lucide-react";
import type { IssuerReport } from "../types";

interface IntakeQueueItem {
  documentName: string;
  sourceOrganization: string;
  reportType: string;
  period: string;
  publicationDate: string;
  sourceUrl: string;
  fileName: string | null;
}

interface DocumentIntakeProps {
  report: IssuerReport;
}

export function DocumentIntake({ report }: DocumentIntakeProps) {
  const [queuedItem, setQueuedItem] = useState<IntakeQueueItem | null>(null);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const selectedFile = formData.get("documentFile");

    setQueuedItem({
      documentName: String(formData.get("documentName") ?? "").trim(),
      sourceOrganization: String(formData.get("sourceOrganization") ?? "").trim(),
      reportType: String(formData.get("reportType") ?? ""),
      period: String(formData.get("period") ?? "").trim(),
      publicationDate: String(formData.get("publicationDate") ?? ""),
      sourceUrl: String(formData.get("sourceUrl") ?? "").trim(),
      fileName:
        selectedFile instanceof File && selectedFile.name
          ? selectedFile.name
          : null,
    });
  }

  return (
    <section className="report-panel intake-panel" aria-labelledby="intake-title">
      <div className="panel-heading">
        <div>
          <span className="report-eyebrow">DOCUMENT INTAKE</span>
          <h2 id="intake-title">Add a source document</h2>
        </div>
        <FileUp aria-hidden="true" size={19} />
      </div>
      <p className="panel-intro">
        Prepare document metadata for this page only. No file is uploaded or stored.
      </p>
      <form className="intake-form" onSubmit={handleSubmit}>
        <label>
          Document title
          <input
            name="documentName"
            type="text"
            required
            defaultValue={report.document.name}
          />
        </label>
        <label>
          Source organisation
          <input
            name="sourceOrganization"
            type="text"
            required
            defaultValue={report.document.sourceOrganization}
          />
        </label>
        <div className="intake-form-row">
          <label>
            Report type
            <select name="reportType" defaultValue={report.periodType}>
              <option value="annual">Annual report</option>
              <option value="interim">Interim report</option>
            </select>
          </label>
          <label>
            Reporting period
            <input name="period" type="text" required defaultValue={report.periodLabel} />
          </label>
        </div>
        <div className="intake-form-row">
          <label>
            Publication date
            <input
              name="publicationDate"
              type="date"
              defaultValue={report.document.publicationDate}
            />
          </label>
          <label>
            Source URL <span className="field-optional">optional</span>
            <input name="sourceUrl" type="url" placeholder="https://" />
          </label>
        </div>
        <label className="file-picker">
          Choose a document <span className="field-optional">PDF, XLSX or CSV</span>
          <input
            name="documentFile"
            type="file"
            accept=".pdf,.xlsx,.xls,.csv"
          />
        </label>
        <button className="button button-primary intake-submit" type="submit">
          Add to local intake queue
        </button>
      </form>
      {queuedItem ? (
        <div className="intake-queued" role="status" aria-live="polite">
          <strong>Metadata added to this page&apos;s local queue</strong>
          <span>{queuedItem.documentName} · {queuedItem.reportType} · {queuedItem.period}</span>
          <span>
            {queuedItem.fileName
              ? `Selected file: ${queuedItem.fileName} (not uploaded)`
              : "No file selected; metadata only."}
          </span>
          <span>
            {queuedItem.sourceOrganization}
            {queuedItem.publicationDate ? ` · Published ${queuedItem.publicationDate}` : ""}
            {queuedItem.sourceUrl ? ` · ${queuedItem.sourceUrl}` : ""}
          </span>
        </div>
      ) : null}
      <div className="intake-notice">
        <Info size={15} aria-hidden="true" />
        <span>
          Intake is a frontend demonstration. The selected file remains on your device,
          is not transmitted, and is not persisted.
        </span>
      </div>
    </section>
  );
}
