import type { ModelValidationReport } from "@/components/model-validation-panel";
/** Typed same-origin client for the allowlisted TEI calculation API. */

export type CalculationPath =
  | "capm"
  | "wacc"
  | "dcf"
  | "dcf/reproducible"
  | "dcf/sensitivity"
  | "ddm/gordon-growth"
  | "ddm/multistage"
  | "ddm/gordon-growth/sensitivity"
  | "fixed-income/bond-price"
  | "fixed-income/ytm"
  | "fixed-income/risk-measures"
  | "fixed-income/credit-spread-risk"
  | "portfolio/stress"
  | "capital-budgeting/npv"
  | "capital-budgeting/mirr"
  | "capital-budgeting/payback"
  | "capital-budgeting/discounted-payback"
  | "academic/descriptive-statistics"
  | "academic/correlation"
  | "academic/regression"
  | "equity/trading-multiples"
  | "equity/peer-multiple"
  | "equity/implied-share-price"
  | "equity/asset-based"
  | "equity/liquidity"
  | "fx/translate"
  | "financial-statements/analyze"
  | "financial-statements/compare"
  | "earnings-quality/analyze"
  | "earnings-quality/compare"
  | "portfolio/return-statistics"
  | "portfolio/xirr"
  | "portfolio/covariance"
  | "portfolio/risk"
  | "portfolio/efficient-frontier"
  | "portfolio/annualize"
  | "benchmark/performance"
  | "recommendation";

export interface CalculationEnvelope<TResult> {
  calculation: string;
  methodology_version: string;
  result: TResult;
  validation_report?: ModelValidationReport;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

async function responseError(response: Response): Promise<Error> {
  const raw = await response.text();
  try {
    const parsed: unknown = JSON.parse(raw);
    if (isRecord(parsed) && typeof parsed.detail === "string") {
      return new Error(parsed.detail);
    }
  } catch {
    // Use the status-based fallback below for non-JSON error bodies.
  }
  return new Error(raw || `Calculation request failed (${response.status}).`);
}

export async function postCalculation<TRequest extends object, TResult>(
  path: CalculationPath,
  input: TRequest,
): Promise<CalculationEnvelope<TResult>> {
  const response = await fetch(`/api/calculations/${path}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(input),
    cache: "no-store",
  });

  if (!response.ok) {
    throw await responseError(response);
  }

  const payload: unknown = await response.json();
  if (
    !isRecord(payload) ||
    typeof payload.calculation !== "string" ||
    typeof payload.methodology_version !== "string" ||
    !("result" in payload)
  ) {
    throw new Error("Calculation service returned an invalid response envelope.");
  }

  return payload as unknown as CalculationEnvelope<TResult>;
}


export interface CalculationServiceHealth {
  status: "ok";
  service: "tei-api";
  version: string;
  timestamp: string;
}

/** Check actual backend reachability through the same-origin server route. */
export async function getCalculationServiceHealth(): Promise<CalculationServiceHealth> {
  const response = await fetch("/api/calculations/health", {
    method: "GET",
    cache: "no-store",
  });
  if (!response.ok) {
    throw await responseError(response);
  }
  const payload: unknown = await response.json();
  if (
    !isRecord(payload) ||
    payload.status !== "ok" ||
    payload.service !== "tei-api" ||
    typeof payload.version !== "string" ||
    typeof payload.timestamp !== "string"
  ) {
    throw new Error("Calculation service returned an invalid health response.");
  }
  return payload as unknown as CalculationServiceHealth;
}


export interface ReproducibleDcfRequest {
  forecast_free_cash_flows: string[];
  wacc: string;
  terminal_growth_rate: string;
  net_debt: string;
  diluted_shares: string;
  other_claims?: string;
  non_operating_assets?: string;
  valuation_date: string;
  currency_code: string;
}

export interface ValuationProvenance {
  valuation_date: string;
  currency_code: string;
  input_snapshot: string;
  result_snapshot: string;
  input_sha256: string;
  result_sha256: string;
}

export interface ReproducibleDcfEnvelope<TResult> extends CalculationEnvelope<TResult> {
  provenance: ValuationProvenance;
}

function isValuationProvenance(value: unknown): value is ValuationProvenance {
  return (
    isRecord(value) &&
    typeof value.valuation_date === "string" &&
    /^\d{4}-\d{2}-\d{2}$/.test(value.valuation_date) &&
    typeof value.currency_code === "string" &&
    /^[A-Z]{3}$/.test(value.currency_code) &&
    typeof value.input_snapshot === "string" &&
    typeof value.result_snapshot === "string" &&
    typeof value.input_sha256 === "string" &&
    /^[a-f0-9]{64}$/.test(value.input_sha256) &&
    typeof value.result_sha256 === "string" &&
    /^[a-f0-9]{64}$/.test(value.result_sha256)
  );
}

/** Run a DCF with a canonical, hash-addressed assumption and result snapshot. */
export async function postReproducibleDcf<TResult = unknown>(
  input: ReproducibleDcfRequest,
): Promise<ReproducibleDcfEnvelope<TResult>> {
  const envelope = await postCalculation<ReproducibleDcfRequest, TResult>(
    "dcf/reproducible",
    input,
  );
  const provenance = (envelope as CalculationEnvelope<TResult> & { provenance?: unknown })
    .provenance;
  if (!isValuationProvenance(provenance)) {
    throw new Error("Calculation service returned invalid DCF provenance.");
  }
  return { ...envelope, provenance } as ReproducibleDcfEnvelope<TResult>;
}



export interface EquityLiquidityObservation {
  session_date: string;
  simple_return: string;
  traded_value: string;
  traded_volume: string;
}

export interface EquityLiquidityRequest {
  observations: EquityLiquidityObservation[];
  shares_outstanding?: string;
}

export interface EquityLiquidityResult {
  observation_count: number;
  trading_day_count: number;
  zero_trading_day_count: number;
  zero_trading_day_ratio: string;
  total_traded_value: string;
  average_traded_value_per_session: string;
  median_traded_value_on_trading_days: string;
  average_amihud_illiquidity_per_tzs_million: string | null;
  average_daily_turnover: string | null;
  shares_outstanding: string | null;
  method_version: string;
}

export interface BuyHoldSellRecommendationRequest {
  issuer_code: string;
  company_name: string;
  as_of: string;
  valuation_upside_pct?: string | null;
  valuation_observed_at?: string | null;
  valuation_source_reference?: string | null;
  valuation_fair_value_per_share?: string | null;
  valuation_current_share_price?: string | null;
  valuation_currency_code?: string | null;
  valuation_price_observed_at?: string | null;
  valuation_price_source_reference?: string | null;
  return_on_equity_pct?: string | null;
  debt_to_equity?: string | null;
  financial_quality_observed_at?: string | null;
  financial_quality_source_reference?: string | null;
  dividend_yield_pct?: string | null;
  dividends_observed_at?: string | null;
  dividends_source_reference?: string | null;
  price_trend_pct?: string | null;
  market_trend_observed_at?: string | null;
  market_trend_source_reference?: string | null;
  zero_trading_day_ratio?: string | null;
  amihud_illiquidity_per_tzs_million?: string | null;
  liquidity_observed_at?: string | null;
  liquidity_source_reference?: string | null;
}

export interface BuyHoldSellRecommendationResult {
  issuer_code: string;
  company_name: string;
  action: "BUY" | "HOLD" | "SELL" | "INSUFFICIENT DATA";
  score: string | null;
  confidence_pct: string;
  data_coverage_pct: string;
  as_of: string;
  methodology_version: string;
  categories: Array<{
    name: string;
    weight_pct: string;
    score: string | null;
    weighted_contribution: string | null;
    explanation: string;
    thresholds: Record<string, string>;
    metrics: Array<{
      name: string;
      value: string;
      unit: string;
      observed_at: string;
      source_reference: string;
    }>;
  }>;
  reasons: string[];
  thresholds: {
    action_score_bands: Record<"BUY" | "HOLD" | "SELL", string>;
    minimum_data_coverage_pct: string;
    required_categories: string[];
    weighting: Record<string, string>;
    score_formula: string;
    confidence_formula: string;
  };
}

/** Calculate liquidity diagnostics from caller-supplied, session-aligned observations. */
export function postEquityLiquidity(
  input: EquityLiquidityRequest,
): Promise<CalculationEnvelope<EquityLiquidityResult>> {
  return postCalculation<EquityLiquidityRequest, EquityLiquidityResult>(
    "equity/liquidity",
    input,
  );
}

/** Score issuer-specific outputs from the existing TEI calculation modules. */
export function postBuyHoldSellRecommendation(
  input: BuyHoldSellRecommendationRequest,
): Promise<CalculationEnvelope<BuyHoldSellRecommendationResult>> {
  return postCalculation<BuyHoldSellRecommendationRequest, BuyHoldSellRecommendationResult>(
    "recommendation",
    input,
  );
}



export interface DatedPortfolioCashFlow {
  flow_date: string;
  amount: string;
}

export interface PortfolioXirrRequest {
  cash_flows: DatedPortfolioCashFlow[];
}

export interface PortfolioXirrResult {
  annualized_xirr: string;
  since_inception_return: string;
  elapsed_days: number;
  cash_flow_count: number;
  day_count_basis: number;
  method_version: string;
}

/** Calculate investor-perspective money-weighted portfolio return (XIRR). */
export function postPortfolioXirr(
  input: PortfolioXirrRequest,
): Promise<CalculationEnvelope<PortfolioXirrResult>> {
  return postCalculation<PortfolioXirrRequest, PortfolioXirrResult>(
    "portfolio/xirr",
    input,
  );
}
