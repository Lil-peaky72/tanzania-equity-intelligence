import {
  getSpreadsheetValue,
  type SpreadsheetRecord,
} from "../../components/spreadsheet-import";

export function getFinancialMetricReturnPairs(
  records: SpreadsheetRecord[],
): string[][] {
  return records.map((record, index) => {
    const asset = getSpreadsheetValue(record, [
      "asset_return",
      "asset_return_percent",
      "asset",
      "portfolio_return",
      "portfolio_return_percent",
      "asset_returns",
    ]);
    const benchmark = getSpreadsheetValue(record, [
      "benchmark_return",
      "benchmark_return_percent",
      "benchmark",
      "market_return",
      "market_return_percent",
      "benchmark_returns",
    ]);

    if (!asset || !benchmark) {
      throw new Error(
        `Row ${index + 1} needs asset_return and benchmark_return columns.`,
      );
    }

    return [asset, benchmark];
  });
}
