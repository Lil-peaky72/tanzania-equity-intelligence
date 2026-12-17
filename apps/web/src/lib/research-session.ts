import { cookies } from "next/headers";

const ACCESS_COOKIE = "tei_research_access";
const REFRESH_COOKIE = "tei_research_refresh";
const SESSION_MAX_AGE = 60 * 60 * 24 * 30;

export interface ResearchUser {
  id: string;
  email: string | null;
  displayName: string | null;
}

export function supabaseConfig() {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL?.replace(/\/$/, "");
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!url || !key) throw new Error("Supabase Auth is not configured for this deployment.");
  return { url, key };
}

function cookieOptions(maxAge: number) {
  return { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax" as const, path: "/", maxAge };
}

export async function storeResearchSession(session: { access_token: string; refresh_token: string; expires_in?: number }) {
  if (!session.access_token || !session.refresh_token) throw new Error("Supabase returned an incomplete session.");
  const store = await cookies();
  store.set(ACCESS_COOKIE, session.access_token, cookieOptions(session.expires_in ?? 3600));
  store.set(REFRESH_COOKIE, session.refresh_token, cookieOptions(SESSION_MAX_AGE));
}

export async function clearResearchSession() {
  const store = await cookies();
  store.set(ACCESS_COOKIE, "", cookieOptions(0));
  store.set(REFRESH_COOKIE, "", cookieOptions(0));
}

export async function getResearchSession(): Promise<{ user: ResearchUser; accessToken: string } | null> {
  const store = await cookies();
  let accessToken = store.get(ACCESS_COOKIE)?.value;
  const refreshToken = store.get(REFRESH_COOKIE)?.value;
  if (!accessToken && !refreshToken) return null;

  const { url, key } = supabaseConfig();
  const userRequest = (token: string) => fetch(`${url}/auth/v1/user`, { headers: { apikey: key, authorization: `Bearer ${token}` }, cache: "no-store" });

  let response = accessToken ? await userRequest(accessToken) : null;
  if (!response?.ok && refreshToken) {
    const refreshed = await fetch(`${url}/auth/v1/token?grant_type=refresh_token`, {
      method: "POST",
      headers: { apikey: key, "content-type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
      cache: "no-store",
    });
    if (refreshed.ok) {
      const session = await refreshed.json() as { access_token?: unknown; refresh_token?: unknown; expires_in?: unknown };
      if (
        typeof session.access_token === "string" && session.access_token.length > 0 &&
        typeof session.refresh_token === "string" && session.refresh_token.length > 0 &&
        (session.expires_in === undefined || (typeof session.expires_in === "number" && Number.isFinite(session.expires_in) && session.expires_in > 0))
      ) {
        await storeResearchSession({
          access_token: session.access_token,
          refresh_token: session.refresh_token,
          expires_in: typeof session.expires_in === "number" ? session.expires_in : undefined,
        });
        accessToken = session.access_token;
        response = await userRequest(accessToken);
      }
    }
  }

  if (!response?.ok || !accessToken) { await clearResearchSession(); return null; }
  const user = await response.json() as { id?: unknown; email?: unknown; user_metadata?: { display_name?: unknown } };
  if (typeof user.id !== "string") { await clearResearchSession(); return null; }
  return { user: { id: user.id, email: typeof user.email === "string" ? user.email : null, displayName: typeof user.user_metadata?.display_name === "string" ? user.user_metadata.display_name : null }, accessToken };
}

export function supabaseRequestHeaders(accessToken: string) {
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!key) throw new Error("Supabase Data API is not configured for this deployment.");
  return { apikey: key, authorization: `Bearer ${accessToken}`, "content-type": "application/json" };
}

export function supabaseRestUrl(path: string) {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL?.replace(/\/$/, "");
  if (!url) throw new Error("Supabase Data API is not configured for this deployment.");
  return `${url}/rest/v1/${path}`;
}
