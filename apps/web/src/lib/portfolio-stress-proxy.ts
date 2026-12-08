export interface PortfolioStressApiPayload {
  scenario_id: string;
  scenario_name: string;
  scenario_type: "hypothetical";
  portfolio_value: string;
  weights: Record<string, string>;
  asset_shocks: Record<string, string>;
  assumption_notes: string;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isFiniteNumericRecord(value: unknown): value is Record<string, number> {
  return (
    isRecord(value) &&
    Object.keys(value).length >= 1 &&
    Object.keys(value).length <= 100 &&
    Object.entries(value).every(
      ([key, item]) => key.trim().length > 0 && typeof item === "number" && Number.isFinite(item),
    )
  );
}

/** Validate and translate the browser stress-test contract into the API contract. */
export function normalizePortfolioStressInput(value: unknown): PortfolioStressApiPayload | null {
  if (!isRecord(value)) return null;

  const { scenarioId, scenarioName, assumptionNotes, portfolioValueTzs, weights, assetShocks } = value;
  if (
    typeof scenarioId !== "string" ||
    scenarioId.trim().length < 1 ||
    scenarioId.length > 128 ||
    typeof scenarioName !== "string" ||
    scenarioName.trim().length < 1 ||
    scenarioName.length > 256 ||
    typeof assumptionNotes !== "string" ||
    assumptionNotes.length > 2048 ||
    typeof portfolioValueTzs !== "number" ||
    !Number.isFinite(portfolioValueTzs) ||
    !isFiniteNumericRecord(weights) ||
    !isFiniteNumericRecord(assetShocks)
  ) {
    return null;
  }

  return {
    scenario_id: scenarioId,
    scenario_name: scenarioName,
    scenario_type: "hypothetical",
    portfolio_value: String(portfolioValueTzs),
    weights: Object.fromEntries(Object.entries(weights).map(([key, amount]) => [key, String(amount)])),
    asset_shocks: Object.fromEntries(Object.entries(assetShocks).map(([key, amount]) => [key, String(amount)])),
    assumption_notes: assumptionNotes,
  };
}
