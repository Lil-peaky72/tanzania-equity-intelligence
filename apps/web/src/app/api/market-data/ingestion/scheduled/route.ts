import { NextResponse } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: Request) {
  const apiUrl = process.env.NEXT_PUBLIC_TEI_API_URL?.replace(/\/$/, "");
  if (!apiUrl) {
    return NextResponse.json(
      { detail: "The TEI API is not configured for scheduled ingestion." },
      { status: 503 },
    );
  }
  const cronSecret = process.env.CRON_SECRET;
  if (!cronSecret) {
    return NextResponse.json(
      { detail: "Scheduled-ingestion credentials are not configured." },
      { status: 503 },
    );
  }
  const target = new URL(
    `${apiUrl}/api/v1/market-data/ingestion/scheduled`,
  );
  target.search = new URL(request.url).search;
  const response = await fetch(target, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${cronSecret}`,
    },
    cache: "no-store",
  });
  const body = await response.arrayBuffer();
  return new NextResponse(body, {
    status: response.status,
    headers: {
      "Content-Type": response.headers.get("content-type") ?? "application/json",
    },
  });
}
