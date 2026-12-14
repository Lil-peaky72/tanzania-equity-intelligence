import { getResearchSession } from "@/lib/research-session";
import { NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

async function forward(request: Request, path: string[]) {
  let session;
  try {
    session = await getResearchSession();
  } catch {
    return NextResponse.json({ detail: "Could not verify the current sign-in session." }, { status: 503 });
  }
  if (!session) return NextResponse.json({ detail: "Sign in to access the issuer-report workflow." }, { status: 401 });

  const apiUrl = process.env.NEXT_PUBLIC_TEI_API_URL?.replace(/\/$/, "");
  if (!apiUrl) return NextResponse.json({ detail: "The TEI API is not configured for this deployment." }, { status: 503 });
  const suffix = path.map(encodeURIComponent).join("/");
  const target = new URL(`${apiUrl}/api/v1/issuer-reports${suffix ? `/${suffix}` : ""}`);
  target.search = new URL(request.url).search;
  const headers = new Headers({ Authorization: `Bearer ${session.accessToken}` });
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("Content-Type", contentType);
  const body = request.method === "GET" ? undefined : await request.arrayBuffer();
  const response = await fetch(target, { method: request.method, headers, body, cache: "no-store" });
  return new NextResponse(await response.arrayBuffer(), {
    status: response.status,
    headers: { "Content-Type": response.headers.get("content-type") ?? "application/json" },
  });
}

export async function GET(request: Request, context: { params: Promise<{ path?: string[] }> }) {
  return forward(request, (await context.params).path ?? []);
}

export async function POST(request: Request, context: { params: Promise<{ path?: string[] }> }) {
  return forward(request, (await context.params).path ?? []);
}
