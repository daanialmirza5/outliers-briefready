import { forward } from "@/lib/server";

export const runtime = "nodejs";

export async function POST(req: Request) {
  const body = await req.text();
  if (body.length > 20_000) return Response.json({ detail: "That request is too long. Paste up to 8,000 characters." }, { status: 413 });
  return forward("/analyze", { method: "POST", body, headers: { "x-forwarded-for": req.headers.get("x-forwarded-for") ?? "" } });
}
