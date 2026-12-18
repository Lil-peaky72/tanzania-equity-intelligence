/**
 * Calendar time-series helpers for TEI charts.
 *
 * Only series whose every `time` is a real ISO calendar date (YYYY-MM-DD) are
 * treated as calendar series. Index-based series (forecast years, sensitivity
 * steps) are deliberately left alone, because "1M" or "monthly" has no meaning
 * for them.
 */

export interface CalendarPoint {
  time: string;
  value: number;
}

export const TIME_RANGES = ["1M", "3M", "6M", "YTD", "1Y", "ALL"] as const;
export type TimeRange = (typeof TIME_RANGES)[number];
export type Granularity = "daily" | "monthly";

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

export function isIsoDate(value: unknown): value is string {
  if (typeof value !== "string" || !ISO_DATE.test(value)) return false;
  const parsed = new Date(`${value}T00:00:00Z`);
  return Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value;
}

function pad(value: number, width = 2): string {
  return String(value).padStart(width, "0");
}

/** Subtract whole calendar months, clamping the day (31 Mar - 1M = 28/29 Feb). */
export function subtractMonths(date: string, months: number): string {
  const [year, month, day] = date.split("-").map(Number);
  const total = year * 12 + (month - 1) - months;
  const targetYear = Math.floor(total / 12);
  const targetMonth = (total % 12) + 1;
  const lastDay = new Date(Date.UTC(targetYear, targetMonth, 0)).getUTCDate();
  return `${pad(targetYear, 4)}-${pad(targetMonth)}-${pad(Math.min(day, lastDay))}`;
}

/** First date (inclusive) of a range ending at `end`, or null for the full series. */
export function rangeStart(range: TimeRange, end: string): string | null {
  switch (range) {
    case "ALL":
      return null;
    case "YTD":
      return `${end.slice(0, 4)}-01-01`;
    case "1M":
      return subtractMonths(end, 1);
    case "3M":
      return subtractMonths(end, 3);
    case "6M":
      return subtractMonths(end, 6);
    case "1Y":
      return subtractMonths(end, 12);
  }
}

/**
 * Returns a strictly ascending, de-duplicated series, or null when any point is
 * not a calendar date or any value is not finite. When two observations share a
 * date the later one in the input wins.
 */
export function normalizeCalendarSeries(
  points: readonly { time: unknown; value: number }[],
): CalendarPoint[] | null {
  if (points.length === 0) return null;
  const byDate = new Map<string, number>();
  for (const point of points) {
    if (!isIsoDate(point.time) || !Number.isFinite(point.value)) return null;
    byDate.set(point.time, point.value);
  }
  return [...byDate.entries()]
    .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
    .map(([time, value]) => ({ time, value }));
}

/**
 * Collapses a sorted series to the last observation of each calendar month.
 * The real date of that observation is kept, so no date is invented.
 */
export function aggregateMonthly(points: readonly CalendarPoint[]): CalendarPoint[] {
  const lastByMonth = new Map<string, CalendarPoint>();
  for (const point of points) lastByMonth.set(point.time.slice(0, 7), point);
  return [...lastByMonth.values()];
}

/** Keeps points inside the range, measured back from the series' last date. */
export function filterByRange(
  points: readonly CalendarPoint[],
  range: TimeRange,
): CalendarPoint[] {
  if (points.length === 0) return [];
  const start = rangeStart(range, points[points.length - 1].time);
  return start === null ? [...points] : points.filter((point) => point.time >= start);
}

export function spanInDays(points: readonly CalendarPoint[]): number {
  if (points.length < 2) return 0;
  const first = Date.parse(`${points[0].time}T00:00:00Z`);
  const last = Date.parse(`${points[points.length - 1].time}T00:00:00Z`);
  return Math.round((last - first) / 86_400_000);
}

export function formatDisplayDate(date: string): string {
  return new Date(`${date}T00:00:00Z`).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}
