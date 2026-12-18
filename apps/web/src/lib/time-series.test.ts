import { describe, expect, it } from "vitest";

import {
  aggregateMonthly,
  filterByRange,
  isIsoDate,
  normalizeCalendarSeries,
  rangeStart,
  spanInDays,
  subtractMonths,
} from "./time-series";

const p = (time: string, value: number) => ({ time, value });

describe("isIsoDate", () => {
  it("accepts real calendar dates only", () => {
    expect(isIsoDate("2026-12-18")).toBe(true);
    expect(isIsoDate("2024-02-29")).toBe(true);
    expect(isIsoDate("2026-02-29")).toBe(false);
    expect(isIsoDate("2026-13-01")).toBe(false);
    expect(isIsoDate("18/12/2026")).toBe(false);
    expect(isIsoDate({ year: 2000, month: 1, day: 1 })).toBe(false);
  });
});

describe("subtractMonths / rangeStart", () => {
  it("clamps the day to the end of shorter months", () => {
    expect(subtractMonths("2026-03-31", 1)).toBe("2026-02-28");
    expect(subtractMonths("2024-03-31", 1)).toBe("2024-02-29");
    expect(subtractMonths("2026-01-15", 1)).toBe("2025-12-15");
    expect(subtractMonths("2026-12-18", 12)).toBe("2025-12-18");
  });

  it("derives each range start from the series end", () => {
    expect(rangeStart("ALL", "2026-12-18")).toBeNull();
    expect(rangeStart("YTD", "2026-12-18")).toBe("2026-01-01");
    expect(rangeStart("1M", "2026-12-18")).toBe("2026-11-18");
    expect(rangeStart("3M", "2026-12-18")).toBe("2026-09-18");
    expect(rangeStart("6M", "2026-12-18")).toBe("2026-06-18");
    expect(rangeStart("1Y", "2026-12-18")).toBe("2025-12-18");
  });
});

describe("normalizeCalendarSeries", () => {
  it("sorts ascending and keeps the latest value for duplicate dates", () => {
    const result = normalizeCalendarSeries([
      p("2026-12-03", 3),
      p("2026-12-01", 1),
      p("2026-12-03", 33),
      p("2026-12-02", 2),
    ]);
    expect(result).toEqual([p("2026-12-01", 1), p("2026-12-02", 2), p("2026-12-03", 33)]);
  });

  it("returns null for index-based, malformed or non-finite series", () => {
    expect(normalizeCalendarSeries([])).toBeNull();
    expect(normalizeCalendarSeries([{ time: { year: 2000, month: 1, day: 1 }, value: 1 }])).toBeNull();
    expect(normalizeCalendarSeries([p("2026-12-01", 1), p("not-a-date", 2)])).toBeNull();
    expect(normalizeCalendarSeries([p("2026-12-01", Number.NaN)])).toBeNull();
  });
});

describe("aggregateMonthly", () => {
  it("keeps the last real observation of each month", () => {
    const monthly = aggregateMonthly([
      p("2026-10-30", 10),
      p("2026-11-03", 11),
      p("2026-11-28", 12),
      p("2026-12-10", 13),
      p("2026-12-17", 14),
    ]);
    expect(monthly).toEqual([p("2026-10-30", 10), p("2026-11-28", 12), p("2026-12-17", 14)]);
  });
});

describe("filterByRange / spanInDays", () => {
  const series = [
    p("2026-01-05", 1),
    p("2026-06-18", 2),
    p("2026-09-18", 3),
    p("2026-11-18", 4),
    p("2026-12-18", 5),
  ];

  it("is measured back from the last observation, inclusive of the start date", () => {
    expect(filterByRange(series, "1M").map((x) => x.time)).toEqual(["2026-11-18", "2026-12-18"]);
    expect(filterByRange(series, "3M").map((x) => x.time)).toEqual([
      "2026-09-18",
      "2026-11-18",
      "2026-12-18",
    ]);
    expect(filterByRange(series, "YTD")).toHaveLength(5);
    expect(filterByRange(series, "ALL")).toHaveLength(5);
    expect(filterByRange([], "1M")).toEqual([]);
  });

  it("measures the span in days", () => {
    expect(spanInDays(series)).toBe(347);
    expect(spanInDays([p("2026-01-01", 1)])).toBe(0);
  });
});
