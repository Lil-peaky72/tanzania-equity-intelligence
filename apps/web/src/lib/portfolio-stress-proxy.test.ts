import { describe, expect, it } from "vitest";
import { normalizePortfolioStressInput } from "./portfolio-stress-proxy";

const validInput = {
  scenarioId: "scenario-1",
  scenarioName: "Market decline",
  assumptionNotes: "Hypothetical shock only",
  portfolioValueTzs: 1_000_000,
  weights: { CRDB: 0.6, TBL: 0.4 },
  assetShocks: { CRDB: -0.1, TBL: -0.2 },
};

describe("portfolio stress proxy input", () => {
  it("maps valid browser input to the API request shape using decimal strings", () => {
    expect(normalizePortfolioStressInput(validInput)).toEqual({
      scenario_id: "scenario-1",
      scenario_name: "Market decline",
      scenario_type: "hypothetical",
      portfolio_value: "1000000",
      weights: { CRDB: "0.6", TBL: "0.4" },
      asset_shocks: { CRDB: "-0.1", TBL: "-0.2" },
      assumption_notes: "Hypothetical shock only",
    });
  });

  it.each([Number.NaN, Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY])(
    "rejects non-finite portfolio values (%s)",
    (portfolioValueTzs) => {
      expect(normalizePortfolioStressInput({ ...validInput, portfolioValueTzs })).toBeNull();
    },
  );

  it.each([Number.NaN, Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY])(
    "rejects non-finite asset weights and shocks (%s)",
    (invalidAmount) => {
      expect(normalizePortfolioStressInput({ ...validInput, weights: { CRDB: invalidAmount } })).toBeNull();
      expect(normalizePortfolioStressInput({ ...validInput, assetShocks: { CRDB: invalidAmount } })).toBeNull();
    },
  );

  it("rejects empty, oversized, or malformed numeric maps", () => {
    expect(normalizePortfolioStressInput({ ...validInput, weights: {} })).toBeNull();
    expect(normalizePortfolioStressInput({ ...validInput, assetShocks: { CRDB: "not-a-number" } })).toBeNull();
    expect(normalizePortfolioStressInput({ ...validInput, weights: { CRDB: { nested: 1 } } })).toBeNull();
  });

  it("rejects incomplete or oversized scenario metadata", () => {
    expect(normalizePortfolioStressInput({ ...validInput, scenarioId: " " })).toBeNull();
    expect(normalizePortfolioStressInput({ ...validInput, scenarioName: "x".repeat(257) })).toBeNull();
    expect(normalizePortfolioStressInput({ ...validInput, assumptionNotes: "x".repeat(2049) })).toBeNull();
    expect(normalizePortfolioStressInput(null)).toBeNull();
  });
});
