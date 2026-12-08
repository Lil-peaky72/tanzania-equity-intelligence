import { NextResponse } from "next/server";
import { getResearchSession } from "@/lib/research-session";

export const runtime = "nodejs";

export async function GET() {
  try {
    const session = await getResearchSession();
    if (!session) return NextResponse.json({ user: null }, { status: 401 });
    return NextResponse.json({ user: session.user });
  } catch {
    return NextResponse.json({ detail: "Could not verify the current sign-in session." }, { status: 503 });
  }
}
