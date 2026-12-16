import { forward } from "@/lib/server";

export const runtime = "nodejs";

export async function POST(req: Request) {
  const body = await req.text();
  if (body.length > 300_000) return Response.json({ detail: "Too much data in one check." }, { status: 413 });
  return forward("/scope-check", { method: "POST", body, headers: { "x-forwarded-for": req.headers.get("x-forwarded-for") ?? "" } });
}
