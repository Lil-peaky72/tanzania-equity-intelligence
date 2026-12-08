import { NextResponse } from "next/server";

export const runtime = "nodejs";

export async function GET() {
  const apiBase = process.env.TEI_API_BASE_URL;
  const serviceSecret = process.env.TEI_API_SHARED_SECRET;
  if (!apiBase || !serviceSecret) {
    return NextResponse.json(
      {
        status: "unconfigured",
        detail: !apiBase
          ? "Calculation service URL is not configured."
          : "Calculation service credentials are not configured on the web deployment.",
      },
      { status: 503 },
    );
  }

  let target: URL;
  try {
    target = new URL("/health", apiBase);
    if (target.protocol !== "https:" && target.hostname !== "localhost" && target.hostname !== "127.0.0.1") {
      return NextResponse.json(
        { status: "unavailable", detail: "Calculation service must use HTTPS." },
        { status: 503 },
      );
    }
  } catch {
    return NextResponse.json(
      { status: "unavailable", detail: "Calculation service URL is invalid." },
      { status: 503 },
    );
  }

  try {
    const upstream = await fetch(target, {
      method: "GET",
      cache: "no-store",
      signal: AbortSignal.timeout(5_000),
    });
    if (!upstream.ok) {
      return NextResponse.json(
        { status: "unavailable", detail: "Calculation service health check failed." },
        { status: 503 },
      );
    }

    const payload: unknown = await upstream.json();
    if (
      typeof payload !== "object" ||
      payload === null ||
      Array.isArray(payload) ||
      (payload as Record<string, unknown>).status !== "ok" ||
      (payload as Record<string, unknown>).service !== "tei-api" ||
      typeof (payload as Record<string, unknown>).version !== "string" ||
      typeof (payload as Record<string, unknown>).timestamp !== "string"
    ) {
      return NextResponse.json(
        { status: "unavailable", detail: "Calculation service returned an invalid health response." },
        { status: 502 },
      );
    }

    const health = payload as {
      status: "ok";
      service: "tei-api";
      version: string;
      timestamp: string;
    };
    return NextResponse.json({
      status: health.status,
      service: health.service,
      version: health.version,
      timestamp: health.timestamp,
    });
  } catch {
    return NextResponse.json(
      { status: "unavailable", detail: "Calculation service could not be reached or timed out." },
      { status: 503 },
    );
  }
}
