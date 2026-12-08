import { describe, expect, it } from "vitest";
import { validateCalculationRunPayload } from "./calculation-run-validation";

const valid = {
  projectId: "9a8b7c6d-5e4f-4a3b-8c7d-6e5f4a3b2c1d",
  calculationKey: "academic.descriptive-statistics",
  methodVersion: "1.0.0",
  engineVersion: "tei-api-1.2.0",
  input: { observations: [1, 2, 3] },
  assumptions: { missingValues: "not-imputed" },
  result: { mean: 2 },
  sourceReferences: ["Dataset: demo"],
  metadata: { sampleDefinition: "Three observations" },
};

describe("validateCalculationRunPayload", () => {
  it("accepts valid snapshots and returns stable SHA-256 fingerprints", () => {
    const first = validateCalculationRunPayload(valid);
    const second = validateCalculationRunPayload({ ...valid, input: { observations: [1, 2, 3] } });
    expect(first.ok).toBe(true);
    expect(first.ok && first.inputSha256).toMatch(/^[a-f0-9]{64}$/);
    expect(first.ok && first.resultSha256).toMatch(/^[a-f0-9]{64}$/);
    expect(first).toEqual(second);
  });

  it("fingerprints object keys independent of insertion order", () => {
    const first = validateCalculationRunPayload({ ...valid, input: { x: 1, y: 2 } });
    const second = validateCalculationRunPayload({ ...valid, input: { y: 2, x: 1 } });
    expect(first.ok && first.inputSha256).toBe(second.ok && second.inputSha256);
  });

  it.each([null, [], "x", 1])("rejects non-object payloads: %s", (body) => {
    expect(validateCalculationRunPayload(body).ok).toBe(false);
  });

  it("rejects invalid project IDs", () => {
    expect(validateCalculationRunPayload({ ...valid, projectId: "bad" }).ok).toBe(false);
  });

  it("rejects missing method or engine versions", () => {
    expect(validateCalculationRunPayload({ ...valid, methodVersion: "" }).ok).toBe(false);
    expect(validateCalculationRunPayload({ ...valid, engineVersion: "" }).ok).toBe(false);
  });

  it("rejects malformed input/result objects and source references", () => {
    expect(validateCalculationRunPayload({ ...valid, input: [] }).ok).toBe(false);
    expect(validateCalculationRunPayload({ ...valid, result: null }).ok).toBe(false);
    expect(validateCalculationRunPayload({ ...valid, sourceReferences: {} }).ok).toBe(false);
  });

  it("rejects snapshots over one megabyte", () => {
    expect(validateCalculationRunPayload({ ...valid, metadata: { large: "x".repeat(1_000_001) } }).ok).toBe(false);
  });

  it("rejects oversized idempotency keys", () => {
    expect(validateCalculationRunPayload({ ...valid, idempotencyKey: "x".repeat(161) }).ok).toBe(false);
  });
});
