export interface StressTestInput {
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

function parseStressResponse(value: unknown): StressTestOutput {
  if (!isRecord(value) || !Array.isArray(value.asset_contributions)) {
    throw new Error("TEI API returned an invalid stress-test response.");
  }

  const assetContributions = value.asset_contributions.map((contribution) => {
    if (!isRecord(contribution) || typeof contribution.asset_id !== "string") {
      throw new Error("TEI API returned an invalid asset contribution.");
    }

    return {
      assetId: contribution.asset_id,
      estimatedImpactTzs: finiteNumber(
        contribution.estimated_impact_tzs,
        "asset contribution",
      ),
    };
  });

  if (typeof value.method_version !== "string") {
    throw new Error("TEI API response is missing its method version.");
  }

  return {
    initialValueTzs: finiteNumber(value.initial_value_tzs, "initial value"),
    stressedValueTzs: finiteNumber(value.stressed_value_tzs, "stressed value"),
    absoluteChangeTzs: finiteNumber(value.absolute_change_tzs, "absolute change"),
    impactPercent: finiteNumber(value.impact_percent, "percentage impact"),
    assetContributions,
    methodVersion: value.method_version,
  };
}

export async function runStressTest(input: StressTestInput): Promise<StressTestOutput> {
  const response = await fetch("/api/portfolio-risk/stress", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      portfolio_value_tzs: input.portfolioValueTzs,
      weights: input.weights,
      asset_shocks: input.assetShocks,
    }),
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
      if (!(error instanceof SyntaxError)) {
        throw error;
      }
    }
    throw new Error(detail);
  }

  let payload: unknown;
  try {
    payload = JSON.parse(responseBody);
  } catch (error) {
    if (!(error instanceof SyntaxError)) {
      throw error;
    }
    throw new Error("TEI API returned invalid JSON for the stress-test result.");
  }

  return parseStressResponse(payload);
}
