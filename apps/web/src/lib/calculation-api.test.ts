import { afterEach, describe, expect, it, vi } from "vitest";
import { postEquityLiquidity, postPortfolioXirr, postReproducibleDcf } from "./calculation-api";

const request = {
  forecast_free_cash_flows: ["100", "120", "140"],
  wacc: "0.10",
  terminal_growth_rate: "0.03",
  net_debt: "50",
  diluted_shares: "10",
  valuation_date: "2026-12-08",
  currency_code: "TZS",
};

const validResponse = {
  calculation: "dcf",
  methodology_version: "1.0.0",
  result: { value_per_share: "28.123456" },
  provenance: {
    valuation_date: "2026-12-08",
    currency_code: "TZS",
    input_snapshot: "{\"wacc\":\"0.10\"}",
    result_snapshot: "{\"value_per_share\":\"28.123456\"}",
    input_sha256: "a".repeat(64),
    result_sha256: "b".repeat(64),
  },
};

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("reproducible DCF client", () => {
  it("calls the same-origin allowlisted route and preserves provenance", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(validResponse), {
        status: 200,
        headers: { "content-type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const response = await postReproducibleDcf(request);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/calculations/dcf/reproducible",
      expect.objectContaining({
        method: "POST",
        cache: "no-store",
        body: JSON.stringify(request),
      }),
    );
    expect(response.provenance.input_sha256).toBe("a".repeat(64));
    expect(response.provenance.result_sha256).toBe("b".repeat(64));
  });

  it("rejects a response with missing or malformed provenance", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ ...validResponse, provenance: { ...validResponse.provenance, input_sha256: "bad" } }), {
          status: 200,
          headers: { "content-type": "application/json" },
        }),
      ),
    );

    await expect(postReproducibleDcf(request)).rejects.toThrow(
      "Calculation service returned invalid DCF provenance.",
    );
  });
});



describe("equity liquidity client", () => {
  it("uses the same-origin allowlisted route and preserves decimal-string inputs", async () => {
    const input = {
      observations: [
        {
          session_date: "2026-01-02",
          simple_return: "0.02",
          traded_value: "2000000",
          traded_volume: "1000",
        },
      ],
      shares_outstanding: "10000",
    };
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          calculation: "equity_liquidity",
          methodology_version: "1.0.0",
          result: {
            observation_count: 1,
            trading_day_count: 1,
            zero_trading_day_count: 0,
            zero_trading_day_ratio: "0",
            total_traded_value: "2000000",
            average_traded_value_per_session: "2000000",
            median_traded_value_on_trading_days: "2000000",
            average_amihud_illiquidity_per_tzs_million: "0.01",
            average_daily_turnover: "0.1",
            shares_outstanding: "10000",
            method_version: "1.0.0",
          },
        }),
        { status: 200, headers: { "content-type": "application/json" } },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    const response = await postEquityLiquidity(input);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/calculations/equity/liquidity",
      expect.objectContaining({
        method: "POST",
        cache: "no-store",
        body: JSON.stringify(input),
      }),
    );
    expect(response.result.average_amihud_illiquidity_per_tzs_million).toBe("0.01");
  });
});



describe("portfolio XIRR client", () => {
  it("sends dated investor cash flows through the same-origin calculation route", async () => {
    const input = {
      cash_flows: [
        { flow_date: "2025-01-01", amount: "-100" },
        { flow_date: "2026-01-01", amount: "110" },
      ],
    };
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          calculation: "portfolio_money_weighted_return",
          methodology_version: "1.0.0",
          result: {
            annualized_xirr: "0.1",
            since_inception_return: "0.1",
            elapsed_days: 365,
            cash_flow_count: 2,
            day_count_basis: 365,
            method_version: "1.0.0",
          },
        }),
        { status: 200, headers: { "content-type": "application/json" } },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    const response = await postPortfolioXirr(input);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/calculations/portfolio/xirr",
      expect.objectContaining({
        method: "POST",
        cache: "no-store",
        body: JSON.stringify(input),
      }),
    );
    expect(response.result.annualized_xirr).toBe("0.1");
    expect(response.result.elapsed_days).toBe(365);
  });
});
