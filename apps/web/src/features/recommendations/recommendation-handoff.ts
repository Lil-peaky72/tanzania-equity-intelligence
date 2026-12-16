import type { EquityLiquidityResult, ReproducibleDcfEnvelope } from "@/lib/calculation-api";

const STORAGE_KEY = "tei-recommendation-handoff-v1";

type DcfHandoffResult = {
  value_per_share: string;
};

export interface RecommendationHandoff {
  fairValue?: string;
  currencyCode?: string;
  valuationSource?: string;
  liquidityZeroTradingRatio?: string;
  liquidityAmihud?: string;
  liquidityObservedAt?: string;
  liquiditySource?: string;
}

function isFiniteNumber(value: unknown): value is string {
  return typeof value === "string" && value.trim() !== "" && Number.isFinite(Number(value));
}

export function dcfRecommendationHandoff(
  result: ReproducibleDcfEnvelope<DcfHandoffResult>,
): RecommendationHandoff {
  return {
    fairValue: result.result.value_per_share,
    currencyCode: result.provenance.currency_code,
    valuationSource: [
      `TEI FCFF DCF ${result.methodology_version}`,
      `valuation date ${result.provenance.valuation_date}`,
      `input SHA-256 ${result.provenance.input_sha256}`,
      `result SHA-256 ${result.provenance.result_sha256}`,
    ].join("; "),
  };
}

export function liquidityRecommendationHandoff(
  result: EquityLiquidityResult,
  observations: Array<{ session_date: string }>,
  calculatedAt: string,
): RecommendationHandoff | null {
  if (result.average_amihud_illiquidity_per_tzs_million === null || !observations.length) {
    return null;
  }
  const sessionDates = observations.map(item => item.session_date).sort();
  return {
    liquidityZeroTradingRatio: result.zero_trading_day_ratio,
    liquidityAmihud: result.average_amihud_illiquidity_per_tzs_million,
    liquidityObservedAt: calculatedAt,
    liquiditySource: [
      `TEI equity-liquidity ${result.method_version}`,
      `${result.observation_count} observed sessions`,
      `session dates ${sessionDates[0]} to ${sessionDates[sessionDates.length - 1]}`,
    ].join("; "),
  };
}

export function saveRecommendationHandoff(handoff: RecommendationHandoff): void {
  window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(handoff));
}

export function consumeRecommendationHandoff(): RecommendationHandoff {
  const serialized = window.sessionStorage.getItem(STORAGE_KEY);
  window.sessionStorage.removeItem(STORAGE_KEY);
  if (!serialized) return {};
  try {
    const value: unknown = JSON.parse(serialized);
    if (typeof value !== "object" || value === null || Array.isArray(value)) return {};
    const candidate = value as Record<string, unknown>;
    const prefill: RecommendationHandoff = {};
    if (
      isFiniteNumber(candidate.fairValue) &&
      Number(candidate.fairValue) > 0 &&
      typeof candidate.currencyCode === "string" &&
      /^[A-Z]{3}$/.test(candidate.currencyCode) &&
      typeof candidate.valuationSource === "string" &&
      candidate.valuationSource.trim()
    ) {
      prefill.fairValue = candidate.fairValue;
      prefill.currencyCode = candidate.currencyCode;
      prefill.valuationSource = candidate.valuationSource;
    }

    if (
      isFiniteNumber(candidate.liquidityZeroTradingRatio) &&
      Number(candidate.liquidityZeroTradingRatio) >= 0 &&
      Number(candidate.liquidityZeroTradingRatio) <= 1 &&
      isFiniteNumber(candidate.liquidityAmihud) &&
      Number(candidate.liquidityAmihud) >= 0 &&
      typeof candidate.liquidityObservedAt === "string" &&
      Number.isFinite(Date.parse(candidate.liquidityObservedAt)) &&
      typeof candidate.liquiditySource === "string" &&
      candidate.liquiditySource.trim()
    ) {
      prefill.liquidityZeroTradingRatio = candidate.liquidityZeroTradingRatio;
      prefill.liquidityAmihud = candidate.liquidityAmihud;
      prefill.liquidityObservedAt = candidate.liquidityObservedAt;
      prefill.liquiditySource = candidate.liquiditySource;
    }
    return prefill;
  } catch {
    return {};
  }
}
