import { forward } from "@/lib/server";

export const runtime = "nodejs";

const TYPES = new Set(["website", "mobile_app", "branding", "content", "dashboard", "general"]);

export async function GET(_req: Request, { params }: { params: Promise<{ type: string }> }) {
  const { type } = await params;
  if (!TYPES.has(type)) return Response.json({ detail: "Unknown project type." }, { status: 404 });
  const res = await forward(`/graph/${type}`);
  // the decision graph changes only on deploy
  if (res.ok) res.headers.set("Cache-Control", "public, max-age=300, s-maxage=3600");
  return res;
}
