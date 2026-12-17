import { describe, expect, it } from "vitest";
import {
  dcfPeriodChartData,
  indexedChartTimeLabel,
  irrCashFlowChartData,
  sensitivityChartData,
} from "./valuation-chart-data";

describe("valuation chart data", () => {
  it("uses the returned DCF forecast and discounted period values", () => {
    const periods = [
      { period: 1, free_cash_flow: "100", present_value: "89.29" },
      { period: 2, free_cash_flow: "-20", present_value: "-15.94" },
    ];

    expect(dcfPeriodChartData(periods, "free_cash_flow")).toEqual([
      { time: { year: 2000, month: 1, day: 1 }, value: 100 },
      { time: { year: 2000, month: 1, day: 2 }, value: -20 },
    ]);
    expect(dcfPeriodChartData(periods, "present_value")[1]?.value).toBe(-15.94);
    expect(indexedChartTimeLabel({ year: 2000, month: 1, day: 2 }, [])).toBe("Year 2");
  });

  it("keeps actual IRR cash-flow dates and investor-perspective signs", () => {
    expect(irrCashFlowChartData([
      { flow_date: "2025-01-31", amount: "-1000" },
      { flow_date: "2026-01-31", amount: "250" },
      { flow_date: "2027-01-31", amount: "1200" },
    ])).toEqual([
      { time: "2025-01-31", value: -1000 },
      { time: "2026-01-31", value: 250 },
      { time: "2027-01-31", value: 1200 },
    ]);
    expect(irrCashFlowChartData([
      { flow_date: "2025-02-30", amount: "100" },
    ])).toEqual([]);
  });

  it("charts each sensitivity row against its matching supplied rate axis", () => {
    const grid = sensitivityChartData({
      wacc_values: ["0.10", "0.12"],
      terminal_growth_rates: ["0.02", "0.03"],
      values_per_share: [["15", "12"], ["18", "14"]],
    });

    expect(grid).toEqual({
      rateAxisLabel: "WACC",
      rateLabels: ["10%", "12%"],
      rows: [
        {
          growthLabel: "2%",
          points: [
            { time: { year: 2000, month: 1, day: 1 }, value: 15 },
            { time: { year: 2000, month: 1, day: 2 }, value: 12 },
          ],
        },
        {
          growthLabel: "3%",
          points: [
            { time: { year: 2000, month: 1, day: 1 }, value: 18 },
            { time: { year: 2000, month: 1, day: 2 }, value: 14 },
          ],
        },
      ],
    });
    expect(indexedChartTimeLabel(
      { year: 2000, month: 1, day: 2 },
      grid?.rateLabels ?? [],
    )).toBe("12%");
  });

  it("uses the DDM cost-of-equity axis when the response is a dividend matrix", () => {
    const grid = sensitivityChartData({
      cost_of_equity_values: ["0.11", "0.13"],
      growth_rates: ["0.02", "0.04"],
      values_per_share: [["20", "16"], ["25", "19"]],
    });

    expect(grid?.rateAxisLabel).toBe("Cost of equity");
    expect(grid?.rateLabels).toEqual(["11%", "13%"]);
  });

  it("does not convert incomplete or non-numeric results to zero-valued points", () => {
    expect(dcfPeriodChartData([
      { period: 1, free_cash_flow: null, present_value: "10" },
    ], "free_cash_flow")).toEqual([]);
    expect(sensitivityChartData({
      cost_of_equity_values: ["0.1", "0.12"],
      growth_rates: ["0.02", "0.03"],
      values_per_share: [["10", "11"], ["12", null]],
    })).toBeNull();
  });
});
