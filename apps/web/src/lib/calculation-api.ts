/** Typed same-origin client for the allowlisted TEI calculation API. */

export type CalculationPath =
  | "capm"
  | "wacc"
  | "dcf"
  | "ddm/gordon-growth"
  | "fixed-income/bond-price"
  | "fixed-income/ytm"
  | "fixed-income/risk-measures"
  | "fixed-income/credit-spread-risk"
  | "portfolio/stress"
  | "capital-budgeting/npv"
  | "capital-budgeting/mirr"
  | "capital-budgeting/payback"
  | "capital-budgeting/discounted-payback"
  | "academic/descriptive-statistics"
  | "academic/correlation"
  | "academic/regression"
  | "equity/trading-multiples"
  | "equity/peer-multiple"
  | "equity/implied-share-price"
  | "fx/translate"
  | "financial-statements/analyze"
  | "financial-statements/compare"
  | "earnings-quality/analyze"
  | "earnings-quality/compare"
  | "portfolio/return-statistics"
  | "portfolio/covariance"
  | "portfolio/risk"
  | "portfolio/annualize"
  | "benchmark/performance";

export interface CalculationEnvelope<TResult> {
  calculation: string;
  methodology_version: string;
  result: TResult;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

async function responseError(response: Response): Promise<Error> {
  const raw = await response.text();
  try {
    const parsed: unknown = JSON.parse(raw);
    if (isRecord(parsed) && typeof parsed.detail === "string") {
      return new Error(parsed.detail);
    }
  } catch {
    // Use the status-based fallback below for non-JSON error bodies.
  }
  return new Error(raw || `Calculation request failed (${response.status}).`);
}

export async function postCalculation<TRequest extends object, TResult>(
  path: CalculationPath,
  input: TRequest,
): Promise<CalculationEnvelope<TResult>> {
  const response = await fetch(`/api/calculations/${path}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(input),
    cache: "no-store",
  });

  if (!response.ok) {
    throw await responseError(response);
  }

  const payload: unknown = await response.json();
  if (
    !isRecord(payload) ||
    typeof payload.calculation !== "string" ||
    typeof payload.methodology_version !== "string" ||
    !("result" in payload)
  ) {
    throw new Error("Calculation service returned an invalid response envelope.");
  }

  return payload as unknown as CalculationEnvelope<TResult>;
}


export interface CalculationServiceHealth {
  status: "ok";
  service: "tei-api";
  version: string;
  timestamp: string;
}

/** Check actual backend reachability through the same-origin server route. */
export async function getCalculationServiceHealth(): Promise<CalculationServiceHealth> {
  const response = await fetch("/api/calculations/health", {
    method: "GET",
    cache: "no-store",
  });
  if (!response.ok) {
    throw await responseError(response);
  }
  const payload: unknown = await response.json();
  if (
    !isRecord(payload) ||
    payload.status !== "ok" ||
    payload.service !== "tei-api" ||
    typeof payload.version !== "string" ||
    typeof payload.timestamp !== "string"
  ) {
    throw new Error("Calculation service returned an invalid health response.");
  }
  return payload as unknown as CalculationServiceHealth;
}
