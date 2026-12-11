import { NextResponse } from "next/server";

/**
 * Share-target fallback. The installed app's service worker normally answers POST /receive
 * in the browser (with files). If it is not running, keep the shared text fields, drop any
 * file, and open the app with the text in the URL.
 */
export async function POST(req: Request) {
  const form = await req.formData().catch(() => null);
  const q = new URLSearchParams();
  for (const k of ["title", "text", "url"]) {
    const v = form?.get(k);
    if (typeof v === "string" && v.trim()) q.set(k, v.slice(0, 6000));
  }
  const qs = q.toString();
  return NextResponse.redirect(new URL(qs ? `/?${qs}` : "/", req.url), 303);
}
