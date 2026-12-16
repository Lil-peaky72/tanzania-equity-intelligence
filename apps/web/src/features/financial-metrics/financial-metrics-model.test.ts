import { describe, expect, it } from "vitest";
import { matrixToRecords } from "../../components/spreadsheet-import";
import { getFinancialMetricReturnPairs } from "./financial-metrics-model";

describe("financial metrics return imports", () => {
  it("accepts percentage-labelled asset and benchmark columns", () => {
    const { records } = matrixToRecords([
      ["Asset Return (%)", "Benchmark Return (%)"],
      ["2.1", "1.5"],
    ]);

    expect(getFinancialMetricReturnPairs(records)).toEqual([["2.1", "1.5"]]);
  });

  it("keeps the existing canonical return headers", () => {
    const { records } = matrixToRecords([
      ["asset_return", "benchmark_return"],
      ["2.1", "1.5"],
    ]);

    expect(getFinancialMetricReturnPairs(records)).toEqual([["2.1", "1.5"]]);
  });

  it("reports the row missing a paired return", () => {
    expect(() =>
      getFinancialMetricReturnPairs([{ asset_return_percent: "2.1" }]),
    ).toThrow("Row 1 needs asset_return and benchmark_return columns.");
  });
});
