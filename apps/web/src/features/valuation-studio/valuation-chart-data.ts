import type { Time } from "lightweight-charts";
import type { TEILineChartPoint } from "@/components/tei-line-chart";

type DcfChartField = "free_cash_flow" | "present_value";

export interface SensitivityChartRow {
  growthLabel: string;
  points: TEILineChartPoint[];
}

export interface SensitivityChartData {
  rateAxisLabel: "WACC" | "Cost of equity";
  rateLabels: string[];
  rows: SensitivityChartRow[];
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function finiteNumber(value: unknown): number | null {
  if (
    typeof value !== "number" &&
    (typeof value !== "string" || !value.trim())
  ) {
    return null;
  }
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function indexedTime(index: number): Time {
  return { year: 2000, month: 1, day: index + 1 };
}

function percentLabel(value: number): string {
  return `${new Intl.NumberFormat("en-TZ", { maximumFractionDigits: 2 }).format(value * 100)}%`;
}

export function dcfPeriodChartData(
  periods: unknown,
  field: DcfChartField,
): TEILineChartPoint[] {
  if (!Array.isArray(periods)) return [];

  const points: TEILineChartPoint[] = [];
  for (const period of periods) {
    if (!isRecord(period)) return [];
    const periodNumber = finiteNumber(period.period);
    const value = finiteNumber(period[field]);
    if (
      periodNumber === null ||
      !Number.isInteger(periodNumber) ||
      periodNumber < 1 ||
      periodNumber > 31 ||
      periodNumber !== points.length + 1 ||
      value === null
    ) {
      return [];
    }
    points.push({ time: indexedTime(periodNumber - 1), value });
  }
  return points;
}

export function irrCashFlowChartData(timeline: unknown): TEILineChartPoint[] {
  if (!Array.isArray(timeline) || !timeline.length) return [];

  const points: TEILineChartPoint[] = [];
  let previousDate = "";
  for (const flow of timeline) {
    if (!isRecord(flow) || typeof flow.flow_date !== "string") return [];
    const { flow_date: flowDate } = flow;
    const value = finiteNumber(flow.amount);
    const date = new Date(`${flowDate}T00:00:00Z`);
    if (
      !/^\d{4}-\d{2}-\d{2}$/.test(flowDate) ||
      !Number.isFinite(date.getTime()) ||
      date.toISOString().slice(0, 10) !== flowDate ||
      flowDate <= previousDate ||
      value === null
    ) {
      return [];
    }
    points.push({ time: flowDate, value });
    previousDate = flowDate;
  }
  return points;
}

export function sensitivityChartData(result: unknown): SensitivityChartData | null {
  if (!isRecord(result) || !Array.isArray(result.values_per_share)) return null;

  const isDcf = Array.isArray(result.wacc_values) &&
    Array.isArray(result.terminal_growth_rates);
  const rateAxis = isDcf ? result.wacc_values : result.cost_of_equity_values;
  const growthAxis = isDcf ? result.terminal_growth_rates : result.growth_rates;
  if (!Array.isArray(rateAxis) || !Array.isArray(growthAxis)) return null;

  const rates = rateAxis.map(finiteNumber);
  const growthValues = growthAxis.map(finiteNumber);
  if (
    rates.length < 2 ||
    growthValues.length < 2 ||
    rates.some(value => value === null) ||
    growthValues.some(value => value === null) ||
    result.values_per_share.length !== growthValues.length
  ) {
    return null;
  }

  const rows: SensitivityChartRow[] = [];
  for (let rowIndex = 0; rowIndex < growthValues.length; rowIndex += 1) {
    const values: unknown = result.values_per_share[rowIndex];
    if (!Array.isArray(values) || values.length !== rates.length) return null;
    const numericValues = values.map(finiteNumber);
    if (numericValues.some(value => value === null)) return null;
    rows.push({
      growthLabel: percentLabel(growthValues[rowIndex] as number),
      points: numericValues.map((value, index) => ({
        time: indexedTime(index),
        value: value as number,
      })),
    });
  }

  return {
    rateAxisLabel: isDcf ? "WACC" : "Cost of equity",
    rateLabels: rates.map(value => percentLabel(value as number)),
    rows,
  };
}

export function indexedChartTimeLabel(
  time: Time,
  labels: readonly string[],
  fallbackPrefix = "Year",
): string {
  if (
    typeof time === "object" &&
    time !== null &&
    !Array.isArray(time) &&
    "year" in time &&
    time.year === 2000 &&
    time.month === 1 &&
    time.day >= 1
  ) {
    const index = time.day - 1;
    return labels[index] ?? `${fallbackPrefix} ${index + 1}`;
  }
  return typeof time === "string" ? time : String(time);
}
