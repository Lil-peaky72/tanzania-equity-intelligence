import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";
export const maxDuration = 60;

const MAX_CSV_BYTES = 25 * 1024 * 1024;
const SERIES_TYPES = new Set([
  "equity_daily_bar",
  "index_daily_level",
  "equity_market_cap",
  "market_daily_summary",
]);

export async function POST(request: NextRequest) {
  const authorization = request.headers.get("authorization") ?? "";
  if (!/^Bearer\s+\S+$/i.test(authorization)) {
    return NextResponse.json({ detail: "A Supabase access token is required." }, { status: 401 });
  }

  const sourceCode = request.nextUrl.searchParams.get("source_code") ?? "";
  const seriesType = request.nextUrl.searchParams.get("series_type") ?? "";
  const filename = request.nextUrl.searchParams.get("filename") ?? "";
  if (!/^[A-Z0-9_]{2,40}$/.test(sourceCode) || !SERIES_TYPES.has(seriesType)) {
    return NextResponse.json({ detail: "Invalid source code or market-data series type." }, { status: 400 });
  }
  if (!/^[^/\\]{5,255}\.csv$/i.test(filename)) {
    return NextResponse.json({ detail: "A valid CSV filename is required." }, { status: 400 });
  }

  const contentType = (request.headers.get("content-type") ?? "").split(";", 1)[0].trim().toLowerCase();
  if (contentType !== "text/csv" && contentType !== "application/octet-stream") {
    return NextResponse.json({ detail: "Content-Type must be text/csv." }, { status: 415 });
  }

  const declaredLength = Number(request.headers.get("content-length") ?? "0");
  if (Number.isFinite(declaredLength) && declaredLength > MAX_CSV_BYTES) {
    return NextResponse.json({ detail: "CSV exceeds the 25 MiB import limit." }, { status: 413 });
  }

  if (!request.body) {
    return NextResponse.json({ detail: "CSV request body is empty." }, { status: 422 });
  }
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let totalBytes = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      totalBytes += value.byteLength;
      if (totalBytes > MAX_CSV_BYTES) {
        await reader.cancel();
        return NextResponse.json({ detail: "CSV exceeds the 25 MiB import limit." }, { status: 413 });
      }
      chunks.push(value);
    }
  } catch {
    return NextResponse.json({ detail: "CSV request body could not be read." }, { status: 400 });
  }
  if (totalBytes === 0) {
    return NextResponse.json({ detail: "CSV request body is empty." }, { status: 422 });
  }
  const body = new Uint8Array(totalBytes);
  let offset = 0;
  for (const chunk of chunks) {
    body.set(chunk, offset);
    offset += chunk.byteLength;
  }

  const apiBase = process.env.TEI_API_BASE_URL;
  if (!apiBase) {
    return NextResponse.json({ detail: "The market-data API is not configured on this deployment." }, { status: 503 });
  }

  let target: URL;
  try {
    target = new URL("/api/v1/market-data/imports/csv", apiBase);
    if (target.protocol !== "https:" && target.hostname !== "localhost" && target.hostname !== "127.0.0.1") {
      return NextResponse.json({ detail: "The market-data API must use HTTPS outside local development." }, { status: 500 });
    }
    target.searchParams.set("source_code", sourceCode);
    target.searchParams.set("series_type", seriesType);
    target.searchParams.set("filename", filename);
  } catch {
    return NextResponse.json({ detail: "TEI_API_BASE_URL is invalid." }, { status: 500 });
  }

  try {
    const upstream = await fetch(target, {
      method: "POST",
      headers: {
        Authorization: authorization,
        "Content-Type": "text/csv",
      },
      body,
      cache: "no-store",
      signal: AbortSignal.timeout(55_000),
    });
    const responseText = await upstream.text();
    let payload: unknown;
    try {
      payload = responseText ? JSON.parse(responseText) : {};
    } catch {
      return NextResponse.json({ detail: "The market-data API returned an invalid response." }, { status: 502 });
    }
    return NextResponse.json(payload, { status: upstream.status });
  } catch {
    return NextResponse.json({ detail: "The market-data API could not be reached or timed out." }, { status: 502 });
  }
}
