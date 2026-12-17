import type { CalculationEnvelope, EquityLiquidityResult, ReproducibleDcfEnvelope } from "@/lib/calculation-api";
import type { MarketBar } from "@/features/market-intelligence/market-intelligence-api";

const STORAGE_KEY = "tei-recommendation-handoff-v1";

type DcfHandoffResult = {
  value_per_share: string;
};

export interface RecommendationHandoff {
  fairValue?: string;
  currencyCode?: string;
  valuationSource?: string;
  valuationObservedAt?: string;
  liquidityZeroTradingRatio?: string;
  liquidityAmihud?: string;
  liquidityObservedAt?: string;
  liquiditySource?: string;
  priceTrendPct?: string;
  trendObservedAt?: string;
  trendSource?: string;
  currentSharePrice?: string;
  priceObservedAt?: string;
  priceSourceReference?: string;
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
    valuationObservedAt: `${result.provenance.valuation_date}T12:00:00.000Z`,
    valuationSource: [
      `TEI FCFF DCF ${result.methodology_version}`,
      `valuation date ${result.provenance.valuation_date}`,
      `input SHA-256 ${result.provenance.input_sha256}`,
      `result SHA-256 ${result.provenance.result_sha256}`,
    ].join("; "),
  };
}

export function ddmRecommendationHandoff(
  result: CalculationEnvelope<DcfHandoffResult>,
  metadata: { currencyCode: string; valuationDate: string; sourceReference?: string },
): RecommendationHandoff {
  return {
    fairValue: result.result.value_per_share,
    currencyCode: metadata.currencyCode,
    valuationObservedAt: `${metadata.valuationDate}T12:00:00.000Z`,
    valuationSource: [
      `TEI Dividend Discount Model ${result.methodology_version}`,
      `valuation date ${metadata.valuationDate}`,
      metadata.sourceReference?.trim() || "caller-supplied DDM assumptions",
    ].join("; "),
  };
}

export function marketTrendRecommendationHandoff(
  instrument: string,
  bars: MarketBar[],
): RecommendationHandoff | null {
  const observations = bars
    .map(bar => ({
      ...bar,
      close: Number(bar.close_price),
      date: Date.parse(`${bar.trade_date}T00:00:00Z`),
    }))
    .filter(bar => Number.isFinite(bar.close) && bar.close > 0 && Number.isFinite(bar.date))
    .sort((a, b) => a.date - b.date);
  if (observations.length < 2) return null;

  const latest = observations[observations.length - 1];
  const cutoff = new Date(latest.date);
  cutoff.setUTCDate(cutoff.getUTCDate() - 90);
  const baseline = [...observations].reverse().find(bar => bar.date <= cutoff.getTime());
  if (!baseline || baseline.close <= 0) return null;
  const sourceCodes = [...new Set(observations.map(bar => bar.source_code).filter(Boolean))];
  const currencyCode = latest.currency_code;
  if (!currencyCode || !/^[A-Z]{3}$/.test(currencyCode)) return null;
  const observedAt = latest.captured_at && Number.isFinite(Date.parse(latest.captured_at))
    ? new Date(latest.captured_at).toISOString()
    : new Date(`${latest.trade_date}T23:59:59.000Z`).toISOString();
  return {
    priceTrendPct: (((latest.close / baseline.close) - 1) * 100).toFixed(6),
    trendObservedAt: observedAt,
    trendSource: `TEI rights-filtered daily bars; ${instrument.toUpperCase()}; ${baseline.trade_date} to ${latest.trade_date}; sources ${sourceCodes.join(", ") || "not identified"}`,
    currentSharePrice: String(latest.close),
    priceObservedAt: observedAt,
    priceSourceReference: `TEI rights-filtered close; ${instrument.toUpperCase()}; ${latest.trade_date}; ${latest.source_code ?? "source not identified"}; ${latest.source_record_reference ?? "record reference unavailable"}`,
    currencyCode,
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
  const serialized = window.sessionStorage.getItem(STORAGE_KEY);
  let existing: Record<string, unknown> = {};
  if (serialized) {
    try {
      const parsed: unknown = JSON.parse(serialized);
      if (typeof parsed === "object" && parsed !== null && !Array.isArray(parsed)) {
        existing = parsed as Record<string, unknown>;
      }
    } catch {
      existing = {};
    }
  }
  window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ ...existing, ...handoff }));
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
      if (typeof candidate.valuationObservedAt === "string" && Number.isFinite(Date.parse(candidate.valuationObservedAt))) {
        prefill.valuationObservedAt = candidate.valuationObservedAt;
      }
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
    if (
      isFiniteNumber(candidate.priceTrendPct) &&
      typeof candidate.trendObservedAt === "string" &&
      Number.isFinite(Date.parse(candidate.trendObservedAt)) &&
      typeof candidate.trendSource === "string" &&
      candidate.trendSource.trim()
    ) {
      prefill.priceTrendPct = candidate.priceTrendPct;
      prefill.trendObservedAt = candidate.trendObservedAt;
      prefill.trendSource = candidate.trendSource;
    }
    if (
      isFiniteNumber(candidate.currentSharePrice) &&
      Number(candidate.currentSharePrice) > 0 &&
      typeof candidate.priceObservedAt === "string" &&
      Number.isFinite(Date.parse(candidate.priceObservedAt)) &&
      typeof candidate.priceSourceReference === "string" &&
      candidate.priceSourceReference.trim()
    ) {
      prefill.currentSharePrice = candidate.currentSharePrice;
      prefill.priceObservedAt = candidate.priceObservedAt;
      prefill.priceSourceReference = candidate.priceSourceReference;
      if (typeof candidate.currencyCode === "string" && /^[A-Z]{3}$/.test(candidate.currencyCode)) {
        prefill.currencyCode = candidate.currencyCode;
      }
    }
    return prefill;
  } catch {
    return {};
  }
}
