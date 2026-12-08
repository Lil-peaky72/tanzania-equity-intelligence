import { describe, expect, it } from "vitest";
import { formatPercent, formatTzs } from "./format-financial";

describe("financial formatting", () => {
  it("formats Tanzanian shilling values in TZS", () => {
    expect(formatTzs(25_400_000)).toBe("TZS 25,400,000");
  });

  it("distinguishes unavailable values from zero", () => {
    expect(formatTzs(null)).toBe("Unavailable");
    expect(formatPercent(undefined)).toBe("Unavailable");
    expect(formatTzs(0)).toBe("TZS 0");
    expect(formatPercent(0)).toBe("0.00%");
  });

  it("formats positive and negative percentages explicitly", () => {
    expect(formatPercent(6.7, 1)).toBe("+6.7%");
    expect(formatPercent(-8.6, 1)).toBe("-8.6%");
  });
});
