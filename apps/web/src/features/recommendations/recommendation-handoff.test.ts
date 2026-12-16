import { describe, expect, it } from "vitest";
import type { EquityLiquidityResult, ReproducibleDcfEnvelope } from "@/lib/calculation-api";
import {
  consumeRecommendationHandoff,
  dcfRecommendationHandoff,
  liquidityRecommendationHandoff,
  saveRecommendationHandoff,
} from "./recommendation-handoff";

describe("recommendation handoffs from completed calculations", () => {
  it("carries DCF value and provenance into the recommendation center", () => {
    const result = {
      methodology_version: "1.0.0",
      result: { value_per_share: "42.50" },
      provenance: {
        currency_code: "TZS",
        valuation_date: "2026-12-15",
        input_sha256: "a".repeat(64),
        result_sha256: "b".repeat(64),
        input_snapshot: "{}",
        result_snapshot: "{}",
      },
    } as ReproducibleDcfEnvelope<{ value_per_share: string }>;

    const parsed = dcfRecommendationHandoff(result);
    expect(parsed.fairValue).toBe("42.50");
    expect(parsed.currencyCode).toBe("TZS");
    expect(parsed.valuationSource).toContain(`input SHA-256 ${"a".repeat(64)}`);
    expect(parsed.valuationSource).toContain(`result SHA-256 ${"b".repeat(64)}`);
  });

  it("carries complete liquidity outputs and the observed session range", () => {
    const result: EquityLiquidityResult = {
      observation_count: 2,
      trading_day_count: 2,
      zero_trading_day_count: 0,
      zero_trading_day_ratio: "0",
      total_traded_value: "300",
      average_traded_value_per_session: "150",
      median_traded_value_on_trading_days: "150",
      average_amihud_illiquidity_per_tzs_million: "0.02",
      average_daily_turnover: null,
      shares_outstanding: null,
      method_version: "1.0.0",
    };
    const handoff = liquidityRecommendationHandoff(
      result,
      [{ session_date: "2026-12-14" }, { session_date: "2026-12-15" }],
      "2026-12-16T07:00:00.000Z",
    );
    expect(handoff).not.toBeNull();
    const parsed = handoff!;
    expect(parsed.liquidityZeroTradingRatio).toBe("0");
    expect(parsed.liquidityAmihud).toBe("0.02");
    expect(parsed.liquidityObservedAt).toBe("2026-12-16T07:00:00.000Z");
    expect(parsed.liquiditySource).toContain("2026-12-14 to 2026-12-15");
  });

  it("does not create partial liquidity prefill when Amihud is unavailable", () => {
    const result: EquityLiquidityResult = {
      observation_count: 1,
      trading_day_count: 0,
      zero_trading_day_count: 1,
      zero_trading_day_ratio: "1",
      total_traded_value: "0",
      average_traded_value_per_session: "0",
      median_traded_value_on_trading_days: "0",
      average_amihud_illiquidity_per_tzs_million: null,
      average_daily_turnover: null,
      shares_outstanding: null,
      method_version: "1.0.0",
    };
    expect(liquidityRecommendationHandoff(
      result,
      [{ session_date: "2026-12-15" }],
      "2026-12-16T07:00:00.000Z",
    )).toBeNull();
  });

  it("consumes only complete, valid, same-tab handoff data", () => {
    const storage = new Map<string, string>([[
      "tei-recommendation-handoff-v1",
      JSON.stringify({
        fairValue: "NaN",
        currencyCode: "TZS",
        valuationSource: "DCF",
        liquidityZeroTradingRatio: "0.1",
      }),
    ]]);
    Object.defineProperty(globalThis, "window", {
      configurable: true,
      value: {
        sessionStorage: {
          getItem: (key: string) => storage.get(key) ?? null,
          removeItem: (key: string) => storage.delete(key),
          setItem: (key: string, value: string) => storage.set(key, value),
        },
      },
    });

    const parsed = consumeRecommendationHandoff();
    expect(parsed).toEqual({});
    expect(storage.has("tei-recommendation-handoff-v1")).toBe(false);
  });

  it("round-trips full calculation handoffs through tab-scoped storage", () => {
    const storage = new Map<string, string>();
    Object.defineProperty(globalThis, "window", {
      configurable: true,
      value: {
        sessionStorage: {
          getItem: (key: string) => storage.get(key) ?? null,
          removeItem: (key: string) => storage.delete(key),
          setItem: (key: string, value: string) => storage.set(key, value),
        },
      },
    });
    const handoff = {
      fairValue: "42.50",
      currencyCode: "TZS",
      valuationSource: "DCF fingerprint",
      liquidityZeroTradingRatio: "0.1",
      liquidityAmihud: "0.02",
      liquidityObservedAt: "2026-12-16T07:00:00.000Z",
      liquiditySource: "TEI equity liquidity",
    };

    saveRecommendationHandoff(handoff);
    expect(consumeRecommendationHandoff()).toEqual(handoff);
    expect(storage.has("tei-recommendation-handoff-v1")).toBe(false);
  });
});
