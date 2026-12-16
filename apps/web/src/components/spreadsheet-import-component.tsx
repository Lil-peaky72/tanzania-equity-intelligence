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
  columnTypes?: Array<"date" | "number" | "text">;
  onRemoveRow?: (rowIndex: number) => void;
  allowAdditionalColumns?: boolean;
  readOnlyColumns?: number[];
}

export function SerialNumberedInputTable({
  headers,
  rows,
  label,
  onCellChange,
  columnTypes = [],
  onRemoveRow,
  allowAdditionalColumns = false,
  readOnlyColumns = [],
}: SerialNumberedInputTableProps) {
  const maxVisibleRows = 100;
  const [pasteWarning, setPasteWarning] = useState("");
  const visibleRows = rows.slice(0, maxVisibleRows);
  if (rows.length < maxVisibleRows) visibleRows.push(headers.map(() => ""));
  if (!visibleRows.length) visibleRows.push(headers.map(() => ""));
  const maxColumns = Math.max(headers.length, ...rows.map((row) => row.length));
  const tableHeaders = [
    ...headers,
    ...Array.from({ length: maxColumns - headers.length }, (_, index) => `Column ${headers.length + index + 1}`),
  ];

  return (
    <div className="tei-numbered-input-preview tei-numbered-input-table" aria-label={label}>
      <table>
        <caption>{label}</caption>
        <thead>
          <tr>
            <th scope="col">S/N</th>
            {tableHeaders.map((header) => <th key={header} scope="col">{header}</th>)}
            {onRemoveRow ? <th scope="col">Action</th> : null}
          </tr>
        </thead>
        <tbody>
          {visibleRows.map((row, rowIndex) => (
            <tr key={rowIndex}>
              <th scope="row">{rowIndex + 1}</th>
              {tableHeaders.map((header, columnIndex) => (
                <td key={header}>
                  <input
                    aria-label={`${header} row ${rowIndex + 1}`}
                    readOnly={readOnlyColumns.includes(columnIndex)}
                    step={columnTypes[columnIndex] === "number" ? "any" : undefined}
                    type={columnTypes[columnIndex] ?? "text"}
                    inputMode={columnTypes[columnIndex] === "date" || columnTypes[columnIndex] === "text" ? undefined : "decimal"}
                    value={row[columnIndex] ?? ""}
                    onChange={(event) => onCellChange(rowIndex, columnIndex, event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key !== "Enter") return;
                      event.preventDefault();
                      const inputs = Array.from(
                        event.currentTarget.closest("table")?.querySelectorAll<HTMLInputElement>("tbody input:not([readonly])") ?? [],
                      );
                      const next = inputs[inputs.indexOf(event.currentTarget) + 1];
                      next?.focus();
                    }}
                    onPaste={(event) => {
                      const pasted = event.clipboardData.getData("text");
                      if (!pasted.includes("\t") && !pasted.includes("\n")) return;
                      event.preventDefault();
                      const pastedRows = pasted.replace(/\r/g, "").split("\n");
                      if (pastedRows.at(-1) === "") pastedRows.pop();
                      const startColumn = columnIndex;
                      let skippedCells = false;
                      pastedRows.forEach((pastedRow, pastedRowIndex) => {
                        pastedRow.split("\t").forEach((value, pastedColumnIndex) => {
                          const targetColumn = startColumn + pastedColumnIndex;
                          if (targetColumn < headers.length || allowAdditionalColumns) {
                            if (rowIndex + pastedRowIndex >= maxVisibleRows) {
                              skippedCells = true;
                              return;
                            }
                            onCellChange(rowIndex + pastedRowIndex, targetColumn, value);
                          } else {
                            skippedCells = true;
                          }
                        });
                      });
                      setPasteWarning(skippedCells
                        ? "Some pasted cells were outside the supported table range and were not applied."
                        : "");
                    }}
                  />
                </td>
              ))}
              {onRemoveRow ? (
                <td>
                  {rowIndex < rows.length
                    ? <button type="button" aria-label={`Remove row ${rowIndex + 1}`} onClick={() => onRemoveRow(rowIndex)}>Remove</button>
                    : null}
                </td>
              ) : null}
            </tr>
          ))}
        </tbody>
      </table>
      <small>Paste a range copied from Excel or press Enter to move to the next cell.</small>
      {pasteWarning ? <small className="tei-numbered-input-warning" role="status">{pasteWarning}</small> : null}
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
