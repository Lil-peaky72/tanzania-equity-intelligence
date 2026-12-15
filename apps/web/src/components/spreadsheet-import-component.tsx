"use client";

import { useState, type ChangeEvent } from "react";
import {
  matrixToRecords,
  parseCsv,
  type SpreadsheetRecord,
} from "./spreadsheet-import";
import "./spreadsheet-import.css";

interface SpreadsheetImportProps {
  title: string;
  instructions: string;
  onImport: (records: SpreadsheetRecord[]) => void;
}

interface SerialNumberedInputPreviewProps {
  headers: string[];
  rows: string[][];
  label: string;
}

interface SerialNumberedInputTableProps {
  headers: string[];
  rows: string[][];
  label: string;
  onCellChange: (rowIndex: number, columnIndex: number, value: string) => void;
}

export function SerialNumberedInputTable({
  headers,
  rows,
  label,
  onCellChange,
}: SerialNumberedInputTableProps) {
  const maxVisibleRows = 100;
  const visibleRows = rows.slice(0, maxVisibleRows);
  if (rows.length < maxVisibleRows) visibleRows.push(headers.map(() => ""));
  if (!visibleRows.length) visibleRows.push(headers.map(() => ""));

  return (
    <div className="tei-numbered-input-preview tei-numbered-input-table" aria-label={label}>
      <table>
        <caption>{label}</caption>
        <thead>
          <tr>
            <th scope="col">S/N</th>
            {headers.map((header) => <th key={header} scope="col">{header}</th>)}
          </tr>
        </thead>
        <tbody>
          {visibleRows.map((row, rowIndex) => (
            <tr key={rowIndex}>
              <th scope="row">{rowIndex + 1}</th>
              {headers.map((header, columnIndex) => (
                <td key={header}>
                  <input
                    aria-label={`${header} row ${rowIndex + 1}`}
                    inputMode="decimal"
                    value={row[columnIndex] ?? ""}
                    onChange={(event) => onCellChange(rowIndex, columnIndex, event.target.value)}
                  />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length > maxVisibleRows
        ? <small>Showing the first {maxVisibleRows} of {rows.length} input rows.</small>
        : null}
    </div>
  );
}

export function SerialNumberedInputPreview({
  headers,
  rows,
  label,
}: SerialNumberedInputPreviewProps) {
  const visibleRows = rows.slice(0, 20);
  if (!visibleRows.length) return null;

  return (
    <div className="tei-numbered-input-preview" aria-label={label}>
      <table>
        <caption>{label}</caption>
        <thead>
          <tr>
            <th scope="col">S/N</th>
            {headers.map((header) => <th key={header} scope="col">{header}</th>)}
          </tr>
        </thead>
        <tbody>
          {visibleRows.map((row, rowIndex) => (
            <tr key={rowIndex}>
              <th scope="row">{rowIndex + 1}</th>
              {headers.map((header, columnIndex) => (
                <td key={header}>{row[columnIndex] ?? ""}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length > visibleRows.length
        ? <small>Showing {visibleRows.length} of {rows.length} input rows.</small>
        : null}
    </div>
  );
}

const MAX_FILE_BYTES = 10 * 1024 * 1024;
const MAX_ROWS = 20_000;
const PREVIEW_ROWS = 12;

export function SpreadsheetImport({
  title,
  instructions,
  onImport,
}: SpreadsheetImportProps) {
  const [headers, setHeaders] = useState<string[]>([]);
  const [records, setRecords] = useState<SpreadsheetRecord[]>([]);
  const [error, setError] = useState("");

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    setError("");
    setHeaders([]);
    setRecords([]);
    if (!file) return;
    if (file.size > MAX_FILE_BYTES) {
      setError("Choose a CSV or XLSX file no larger than 10 MB.");
      return;
    }

    try {
      const extension = file.name.toLowerCase().split(".").pop();
      let matrix: unknown[][];
      if (extension === "csv") {
        matrix = parseCsv(await file.text());
      } else if (extension === "xlsx") {
        const { readSheet } = await import("read-excel-file/browser");
        matrix = await readSheet(file, 1);
      } else {
        throw new Error("Choose a .csv or .xlsx spreadsheet.");
      }
      const parsed = matrixToRecords(matrix);
      if (parsed.records.length > MAX_ROWS) {
        throw new Error("The spreadsheet exceeds the 20,000-row import limit.");
      }
      setHeaders(parsed.headers);
      setRecords(parsed.records);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not read the spreadsheet.");
    } finally {
      event.target.value = "";
    }
  }

  function applyImport() {
    setError("");
    try {
      onImport(records);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not apply spreadsheet rows.");
    }
  }

  return (
    <section className="tei-spreadsheet-import" aria-label={title}>
      <div className="tei-spreadsheet-import-heading">
        <div>
          <strong>{title}</strong>
          <small>{instructions}</small>
        </div>
        <label className="tei-spreadsheet-file">
          Choose CSV / XLSX
          <input
            type="file"
            accept=".csv,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            onChange={(event) => void handleFileChange(event)}
          />
        </label>
      </div>
      <small className="tei-spreadsheet-local-note">Parsed in this browser only; the file is not uploaded.</small>
      {error ? <p className="tei-spreadsheet-error" role="alert">{error}</p> : null}
      {records.length ? (
        <>
          <div className="tei-spreadsheet-preview">
            <table>
              <thead>
                <tr><th scope="col">S/N</th>{headers.map((header) => <th key={header} scope="col">{header.replaceAll("_", " ")}</th>)}</tr>
              </thead>
              <tbody>
                {records.slice(0, PREVIEW_ROWS).map((record, rowIndex) => (
                  <tr key={rowIndex}>
                    <td>{rowIndex + 1}</td>
                    {headers.map((header) => <td key={header}>{record[header]}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="tei-spreadsheet-import-footer">
            <small>
              Previewing {Math.min(records.length, PREVIEW_ROWS)} of {records.length} data rows.
            </small>
            <button type="button" onClick={applyImport}>Use {records.length} rows</button>
          </div>
        </>
      ) : null}
    </section>
  );
}
