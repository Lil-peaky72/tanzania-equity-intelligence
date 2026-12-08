export interface StressTestInput {
  scenarioId: string;
  scenarioName: string;
  assumptionNotes: string;
  portfolioValueTzs: number;
  weights: Record<string, number>;
  assetShocks: Record<string, number>;
}

export interface StressTestOutput {
  initialValueTzs: number;
  stressedValueTzs: number;
  absoluteChangeTzs: number;
  impactPercent: number;
  assetContributions: Array<{
    assetId: string;
    estimatedImpactTzs: number;
  }>;
  methodVersion: string;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function finiteNumber(value: unknown, field: string): number {
  const parsed = typeof value === "number" ? value : Number(value);
  if (!Number.isFinite(parsed)) {
    throw new Error(`TEI API returned an invalid ${field}.`);
  }
  return parsed;
}

export async function runStressTest(input: StressTestInput): Promise<StressTestOutput> {
  const response = await fetch("/api/portfolio-risk/stress", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(input),
  });
  const responseBody = await response.text();

  if (!response.ok) {
    let detail = responseBody || `Stress test failed (${response.status}).`;
    try {
      const errorBody: unknown = JSON.parse(responseBody);
      if (isRecord(errorBody) && typeof errorBody.detail === "string") {
        detail = errorBody.detail;
      }
    } catch (error) {
      if (!(error instanceof SyntaxError)) throw error;
    }
    throw new Error(detail);
  }

  let payload: unknown;
  try {
    payload = JSON.parse(responseBody);
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error;
    throw new Error("TEI API returned invalid JSON for the stress-test result.");
  }

  if (!isRecord(payload) || !isRecord(payload.result)) {
    throw new Error("TEI API returned an invalid calculation envelope.");
  }
  const result = payload.result;
  if (!Array.isArray(result.asset_impacts) || typeof result.method_version !== "string") {
    throw new Error("TEI API returned an invalid portfolio stress result.");
  }

  const assetContributions = result.asset_impacts.map((item) => {
    if (!isRecord(item) || typeof item.asset_id !== "string") {
      throw new Error("TEI API returned an invalid asset impact.");
    }
    return {
      assetId: item.asset_id,
      estimatedImpactTzs: finiteNumber(item.profit_loss, "asset impact"),
    };
  });

  return {
    initialValueTzs: finiteNumber(result.initial_portfolio_value, "initial value"),
    stressedValueTzs: finiteNumber(result.stressed_portfolio_value, "stressed value"),
    absoluteChangeTzs: finiteNumber(result.total_profit_loss, "portfolio impact"),
    impactPercent: finiteNumber(result.portfolio_return, "portfolio return") * 100,
    assetContributions,
    methodVersion: result.method_version,
  };
}
