import { NextRequest, NextResponse } from "next/server";
import { getResearchSession, supabaseConfig } from "@/lib/research-session";

export const runtime = "nodejs";

export async function GET() {
  try {
    const session = await getResearchSession();
    if (!session) return NextResponse.json({ detail: "Sign in to view your profile." }, { status: 401 });
    return NextResponse.json({ user: session.user });
  } catch {
    return NextResponse.json({ detail: "Could not load the account profile." }, { status: 503 });
  }
}

export async function PATCH(request: NextRequest) {
  let body: { displayName?: unknown };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "Enter a valid display name." }, { status: 400 });
  }
  const displayName = typeof body.displayName === "string" ? body.displayName.trim() : "";
  if (!displayName || displayName.length > 120) {
    return NextResponse.json({ detail: "Display name must be between 1 and 120 characters." }, { status: 400 });
  }

  try {
    const session = await getResearchSession();
    if (!session) return NextResponse.json({ detail: "Sign in to update your profile." }, { status: 401 });
    const config = supabaseConfig();
    const response = await fetch(`${config.url}/auth/v1/user`, {
      method: "PUT",
      headers: {
        apikey: config.key,
        authorization: `Bearer ${session.accessToken}`,
        "content-type": "application/json",
      },
      body: JSON.stringify({ data: { display_name: displayName } }),
      cache: "no-store",
    });
    if (!response.ok) {
      return NextResponse.json({ detail: "The account profile could not be updated." }, { status: 502 });
    }
    return NextResponse.json({ updated: true, displayName });
  } catch {
    return NextResponse.json({ detail: "The account profile service is unavailable." }, { status: 503 });
  }
}
