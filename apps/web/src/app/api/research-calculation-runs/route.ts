import { NextRequest, NextResponse } from "next/server";
import {
  getResearchSession,
  supabaseRequestHeaders,
  supabaseRestUrl,
} from "@/lib/research-session";
import { validateCalculationRunPayload } from "@/lib/calculation-run-validation";

export const runtime = "nodejs";

async function readPayload(response: Response) {
  const raw = await response.text();
  let payload: unknown = null;
  try { payload = raw ? JSON.parse(raw) : null; } catch { /* handled below */ }
  if (!response.ok) {
    const detail = typeof payload === "object" && payload !== null && "message" in payload
      ? String((payload as { message: unknown }).message)
      : "The calculation snapshot could not be saved.";
    throw new Error(detail);
  }
  return payload;
}

export async function GET(request: NextRequest) {
  try {
    const session = await getResearchSession();
    if (!session) return NextResponse.json({ detail: "Sign in to access calculation history." }, { status: 401 });
    const projectId = request.nextUrl.searchParams.get("projectId");
    if (!projectId) return NextResponse.json({ detail: "A research project ID is required." }, { status: 400 });

    const query = new URLSearchParams({
      select: "id,calculation_key,method_version,engine_version,input_payload,assumptions,result_payload,source_references,metadata,input_sha256,result_sha256,created_at",
      project_id: `eq.${projectId}`,
      owner_id: `eq.${session.user.id}`,
      order: "created_at.desc",
      limit: "100",
    });
    const response = await fetch(`${supabaseRestUrl("research_calculation_runs")}?${query}`, {
      headers: supabaseRequestHeaders(session.accessToken),
      cache: "no-store",
    });
    const runs = await readPayload(response);
    return NextResponse.json({ runs });
  } catch (error) {
    return NextResponse.json({ detail: error instanceof Error ? error.message : "Could not load calculation history." }, { status: 503 });
  }
}

export async function POST(request: NextRequest) {
  try {
    const session = await getResearchSession();
    if (!session) return NextResponse.json({ detail: "Sign in before saving a calculation snapshot." }, { status: 401 });

    let body: unknown;
    try { body = await request.json(); } catch {
      return NextResponse.json({ detail: "The calculation-run payload must be valid JSON." }, { status: 400 });
    }
    const validated = validateCalculationRunPayload(body);
    if (!validated.ok) return NextResponse.json({ detail: validated.detail }, { status: 400 });

    const { value, inputSha256, resultSha256 } = validated;
    const headers = supabaseRequestHeaders(session.accessToken);
    const response = await fetch(supabaseRestUrl("research_calculation_runs"), {
      method: "POST",
      headers: { ...headers, prefer: "return=representation" },
      body: JSON.stringify({
        project_id: value.projectId,
        owner_id: session.user.id,
        calculation_key: value.calculationKey,
        method_version: value.methodVersion,
        engine_version: value.engineVersion,
        input_payload: value.input,
        assumptions: value.assumptions,
        result_payload: value.result,
        source_references: value.sourceReferences,
        metadata: value.metadata,
        input_sha256: inputSha256,
        result_sha256: resultSha256,
        idempotency_key: value.idempotencyKey ?? null,
      }),
      cache: "no-store",
    });
    const saved = await readPayload(response) as Array<{ id: string; created_at: string }>;
    if (!saved[0]?.id) throw new Error("The calculation snapshot was not returned after saving.");
    return NextResponse.json({ id: saved[0].id, createdAt: saved[0].created_at, inputSha256, resultSha256 }, { status: 201 });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Could not save calculation snapshot.";
    const status = message.includes("duplicate key") ? 409 : 503;
    return NextResponse.json({ detail: status === 409 ? "This calculation snapshot has already been saved." : message }, { status });
  }
}
