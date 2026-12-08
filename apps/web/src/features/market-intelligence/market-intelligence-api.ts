export interface MarketSource {
  source_code: string;
  name?: string;
  provider_name?: string;
  rights_status?: string;
  permitted_uses?: string[];
  [key: string]: unknown;
}
export interface MarketCoverage {
  source_code?: string;
  series_type?: string;
  instrument_code?: string;
  index_code?: string;
  first_observation?: string;
  last_observation?: string;
  observation_count?: number;
  [key: string]: unknown;
}
export interface MarketBar {
  trade_date: string;
  open?: string | number | null;
  high?: string | number | null;
  low?: string | number | null;
  close?: string | number | null;
  volume?: string | number | null;
  turnover?: string | number | null;
  [key: string]: unknown;
}
export interface MarketSession {
  access_token: string;
  user: { id: string; email?: string };
}
function settings() {
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  const apiUrl = process.env.NEXT_PUBLIC_TEI_API_URL;
  if (!supabaseUrl || !anonKey || !apiUrl) {
    throw new Error("Market intelligence needs the public Supabase URL, publishable key and TEI API URL configured.");
  }
  return { supabaseUrl: supabaseUrl.replace(/\/$/, ""), anonKey, apiUrl: apiUrl.replace(/\/$/, "") };
}
async function errorMessage(response: Response) {
  try {
    const body = await response.json();
    return typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? body);
  } catch { return `Request failed (HTTP ${response.status}).`; }
}
export async function marketSignIn(email: string, password: string): Promise<MarketSession> {
  const config = settings();
  const response = await fetch(`${config.supabaseUrl}/auth/v1/token?grant_type=password`, {
    method: "POST",
    headers: { apikey: config.anonKey, "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!response.ok) throw new Error(await errorMessage(response));
  return response.json() as Promise<MarketSession>;
}
async function marketGet<T>(path: string, token: string): Promise<T> {
  const config = settings();
  const response = await fetch(`${config.apiUrl}/api/v1/market-data${path}`, {
    headers: { Authorization: `Bearer ${token}` }, cache: "no-store",
  });
  if (!response.ok) throw new Error(await errorMessage(response));
  return response.json() as Promise<T>;
}
export const marketApi = {
  sources: (token: string) => marketGet<{ sources: MarketSource[] }>("/sources", token),
  coverage: (token: string) => marketGet<{ coverage: MarketCoverage[]; analytics_rule: string }>("/coverage", token),
  bars: (token: string, instrument: string, start: string, end: string) =>
    marketGet<{ records: MarketBar[]; count: number; rights_filter: string }>(
      `/equity-daily-bars?instrument_code=${encodeURIComponent(instrument)}&start_date=${encodeURIComponent(start)}&end_date=${encodeURIComponent(end)}&limit=500`, token,
    ),
};
