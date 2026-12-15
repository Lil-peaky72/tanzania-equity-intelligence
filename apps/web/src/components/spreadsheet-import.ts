export type SpreadsheetRecord = Record<string, string>;

export function getSpreadsheetValue(
  record: SpreadsheetRecord,
  names: string[],
): string {
  for (const name of names) {
    const key = normalizeSpreadsheetHeader(name);
    const value = record[key]?.trim();
    if (value) return value;
  }
  return "";
}

export function normalizeSpreadsheetHeader(value: string): string {
  return value
    .trim()
    .toLowerCase()
    .replace(/[%]/g, " percent ")
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

export function parseCsv(text: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let cell = "";
  let quoted = false;

  for (let index = 0; index < text.length; index += 1) {
    const character = text[index];
    if (quoted) {
      if (character === '"' && text[index + 1] === '"') {
        cell += '"';
        index += 1;
      } else if (character === '"') {
        quoted = false;
      } else {
        cell += character;
      }
    } else if (character === '"' && cell.length === 0) {
      quoted = true;
    } else if (character === ",") {
      row.push(cell);
      cell = "";
    } else if (character === "\n" || character === "\r") {
      row.push(cell);
      cell = "";
      if (row.some((value) => value.trim() !== "")) rows.push(row);
      row = [];
      if (character === "\r" && text[index + 1] === "\n") index += 1;
    } else {
      cell += character;
    }
  }
  if (quoted) throw new Error("CSV contains an unclosed quoted field.");
  row.push(cell);
  if (row.some((value) => value.trim() !== "")) rows.push(row);
  return rows;
}

function cellText(value: unknown): string {
  if (value === null || value === undefined) return "";
  if (value instanceof Date) return value.toISOString().slice(0, 10);
  return String(value).trim();
}

export function matrixToRecords(matrix: unknown[][]): {
  headers: string[];
  records: SpreadsheetRecord[];
} {
  const nonEmptyRows = matrix.filter((row) =>
    row.some((value) => cellText(value) !== ""),
  );
  if (nonEmptyRows.length < 2) {
    throw new Error("The spreadsheet needs a header row and at least one data row.");
  }

  const rawHeaders = nonEmptyRows[0].map(cellText);
  const headers = rawHeaders.map((header, index) =>
    normalizeSpreadsheetHeader(header) || `column_${index + 1}`,
  );
  if (new Set(headers).size !== headers.length) {
    throw new Error("The spreadsheet contains duplicate column headings.");
  }

  const records = nonEmptyRows.slice(1).map((row) =>
    Object.fromEntries(headers.map((header, index) => [header, cellText(row[index])]))
  );
  return { headers, records };
}
