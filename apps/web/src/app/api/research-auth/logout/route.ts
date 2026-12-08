import { NextResponse } from "next/server";
import { clearResearchSession, getResearchSession } from "@/lib/research-session";

export const runtime = "nodejs";

export async function POST() {
  try {
    const session = await getResearchSession();
    if (session) {
      const url = process.env.NEXT_PUBLIC_SUPABASE_URL?.replace(/\/$/, "");
      const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
      if (url && key) {
        await fetch(`${url}/auth/v1/logout`, {
          method: "POST",
          headers: { apikey: key, authorization: `Bearer ${session.accessToken}` },
          cache: "no-store",
        });
      }
    }
  } catch {
    // Local cookies are still cleared if remote revocation is temporarily unavailable.
  }
  await clearResearchSession();
  return NextResponse.json({ signedOut: true });
}
