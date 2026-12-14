export interface MarketSource {
  source_code: string;
  display_name: string;
  rights_status?: string;
  permitted_uses?: string[];
  [key: string]: unknown;
}
export interface MarketCoverage {
  source_code?: string;
  series_type?: string;
  series_code?: string;
  first_trade_date?: string;
  last_trade_date?: string;
  observation_count?: number;
  [key: string]: unknown;
}
export interface MarketBar {
  trade_date: string;
  currency_code?: string;
  source_code?: string;
  source_record_reference?: string;
  captured_at?: string;
  open_price?: string | number | null;
  high_price?: string | number | null;
  low_price?: string | number | null;
  close_price?: string | number | null;
  volume?: string | number | null;
  turnover?: string | number | null;
  [key: string]: unknown;
}
export interface MarketUser { id: string; email?: string | null }
export type MarketSeriesType =
  | "equity_daily_bar"
  | "index_daily_level"
  | "equity_market_cap"
  | "market_daily_summary";
export interface MarketImportResult {
  batch: {
    id: string;
    filename: string;
    content_sha256: string;
    accepted_count: number;
    quarantined_count: number;
    duplicate_count: number;
    status: string;
  };
  accepted: unknown[];
  quarantined: Array<{
    row_number: number;
    raw_record: Record<string, string>;
    errors: string[];
  }>;
  duplicates: number;
}
async function errorMessage(response: Response) {
  try {
    const body = await response.json();
    return typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? body);
  } catch { return `Request failed (HTTP ${response.status}).`; }
}
async function marketGet<T>(path: string): Promise<T> {
  const response = await fetch(`/api/market-data${path}`, {
    cache: "no-store",
  });
  if (!response.ok) throw new Error(await errorMessage(response));
  return response.json() as Promise<T>;
}
async function marketPost<T>(path: string, body: BodyInit, contentType: string): Promise<T> {
  const response = await fetch(`/api/market-data${path}`, {
    method: "POST",
    headers: { "Content-Type": contentType },
    body,
    cache: "no-store",
  });
  if (!response.ok) throw new Error(await errorMessage(response));
  return response.json() as Promise<T>;
}
export const marketApi = {
  sources: () => marketGet<{ sources: MarketSource[] }>("/sources"),
  coverage: () => marketGet<{ coverage: MarketCoverage[]; analytics_rule: string }>("/coverage"),
  bars: (instrument: string, start: string, end: string) =>
    marketGet<{ records: MarketBar[]; count: number; rights_filter: string }>(
      `/equity-daily-bars?instrument_code=${encodeURIComponent(instrument)}&start_date=${encodeURIComponent(start)}&end_date=${encodeURIComponent(end)}&limit=500`,
    ),
  importCsv: (sourceCode: string, seriesType: MarketSeriesType, file: File) =>
    marketPost<MarketImportResult>(
      `/imports/csv?source_code=${encodeURIComponent(sourceCode)}&series_type=${encodeURIComponent(seriesType)}&filename=${encodeURIComponent(file.name)}`,
      file,
      "text/csv",
    ),
};
