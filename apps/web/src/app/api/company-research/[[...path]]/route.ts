import { getResearchSession } from "@/lib/research-session";
import { NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: Request, context: { params: Promise<{ path?: string[] }> }) {
  let session;
  try {
    session = await getResearchSession();
  } catch {
    return NextResponse.json({ detail: "Could not verify the current sign-in session." }, { status: 503 });
  }
  if (!session) return NextResponse.json({ detail: "Sign in to access approved issuer research." }, { status: 401 });

  const apiUrl = process.env.NEXT_PUBLIC_TEI_API_URL?.replace(/\/$/, "");
  if (!apiUrl) return NextResponse.json({ detail: "The TEI API is not configured for this deployment." }, { status: 503 });
  const { path = [] } = await context.params;
  const target = new URL(`${apiUrl}/api/v1/issuer-reports${path.length ? `/${path.map(encodeURIComponent).join("/")}` : ""}`);
  target.search = new URL(request.url).search;
  const response = await fetch(target, {
    headers: { Authorization: `Bearer ${session.accessToken}` },
    cache: "no-store",
  });
  return new NextResponse(await response.arrayBuffer(), {
    status: response.status,
    headers: { "Content-Type": response.headers.get("content-type") ?? "application/json" },
  });
}
