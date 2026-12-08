import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";

export async function POST(request: NextRequest) {
  const apiBase = process.env.TEI_API_BASE_URL;
  const serviceSecret = process.env.TEI_API_SHARED_SECRET;
  if (!serviceSecret) {
    return NextResponse.json(
      { detail: "The calculation service credential is not configured on the web deployment." },
      { status: 503 },
    );
  }
  if (!apiBase) {
    return NextResponse.json(
      { detail: "The calculation service is not configured. Set TEI_API_BASE_URL on the web deployment." },
      { status: 503 },
    );
  }

  let input: unknown;
  try {
    input = await request.json();
  } catch {
    return NextResponse.json({ detail: "Request body must be valid JSON." }, { status: 400 });
  }

  if (typeof input !== "object" || input === null || Array.isArray(input)) {
    return NextResponse.json({ detail: "Request body must be an object." }, { status: 400 });
  }

  const value = input as Record<string, unknown>;
  if (
    typeof value.scenarioId !== "string" ||
    typeof value.scenarioName !== "string" ||
    typeof value.assumptionNotes !== "string" ||
    typeof value.portfolioValueTzs !== "number" ||
    typeof value.weights !== "object" || value.weights === null || Array.isArray(value.weights) ||
    typeof value.assetShocks !== "object" || value.assetShocks === null || Array.isArray(value.assetShocks)
  ) {
    return NextResponse.json({ detail: "Portfolio stress input is incomplete or malformed." }, { status: 422 });
  }

  const toDecimalStrings = (record: Record<string, unknown>) =>
    Object.fromEntries(
      Object.entries(record).map(([key, item]) => [key, String(item)]),
    );

  let target: URL;
  try {
    target = new URL("/api/v1/calculations/portfolio/stress", apiBase);
  } catch {
    return NextResponse.json({ detail: "TEI_API_BASE_URL is invalid." }, { status: 500 });
  }

  try {
    const upstream = await fetch(target, {
      method: "POST",
      headers: { "content-type": "application/json", "x-tei-api-key": serviceSecret },
      cache: "no-store",
      body: JSON.stringify({
        scenario_id: value.scenarioId,
        scenario_name: value.scenarioName,
        scenario_type: "hypothetical",
        portfolio_value: String(value.portfolioValueTzs),
        weights: toDecimalStrings(value.weights as Record<string, unknown>),
        asset_shocks: toDecimalStrings(value.assetShocks as Record<string, unknown>),
        assumption_notes: value.assumptionNotes,
      }),
    });
    const body = await upstream.json().catch(() => ({ detail: "Calculation service returned invalid JSON." }));
    return NextResponse.json(body, { status: upstream.status });
  } catch {
    return NextResponse.json(
      { detail: "The calculation service could not be reached. Check TEI_API_BASE_URL and backend availability." },
      { status: 502 },
    );
  }
}
