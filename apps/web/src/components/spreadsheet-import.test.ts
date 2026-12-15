import { describe, expect, it } from "vitest";
import {
  getSpreadsheetValue,
  matrixToRecords,
  normalizeSpreadsheetHeader,
  parseCsv,
} from "./spreadsheet-import";

describe("spreadsheet import parsing", () => {
  it("parses quoted CSV fields, escaped quotes, and embedded newlines", () => {
    expect(parseCsv('name,note\r\n"Company, Ltd","said ""hello"""\r\n"Second\nline",ok'))
      .toEqual([
        ["name", "note"],
        ["Company, Ltd", 'said "hello"'],
        ["Second\nline", "ok"],
      ]);
  });

  it("normalizes headers and maps spreadsheet dates to ISO text", () => {
    const parsed = matrixToRecords([
      ["Trade Date", "Return (%)", "Traded value"],
      [new Date("2026-02-01T00:00:00Z"), 2.5, 1200],
    ]);
    expect(parsed.headers).toEqual(["trade_date", "return_percent", "traded_value"]);
    expect(parsed.records).toEqual([{
      trade_date: "2026-02-01",
      return_percent: "2.5",
      traded_value: "1200",
    }]);
  });

  it("looks up normalized aliases and rejects duplicate headings", () => {
    expect(normalizeSpreadsheetHeader("Flow Date")).toBe("flow_date");
    expect(getSpreadsheetValue({ date: "2026-01-01" }, ["flow_date", "date"]))
      .toBe("2026-01-01");
    expect(() => matrixToRecords([["Trade Date", "trade-date"], ["a", "b"]]))
      .toThrow("duplicate column headings");
  });
});
