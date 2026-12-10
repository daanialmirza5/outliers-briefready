import "server-only";

export const API_URL = (process.env.API_URL ?? "https://outliers-briefready-api.vercel.app").replace(/\/$/, "");

/** Forward a request to the FastAPI brief engine, keeping status codes and JSON bodies. */
export async function forward(path: string, init?: RequestInit): Promise<Response> {
  try {
    const res = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
      cache: "no-store",
      signal: AbortSignal.timeout(28_000),
    });
    const body = await res.text();
    return new Response(body, { status: res.status, headers: { "Content-Type": "application/json" } });
  } catch {
    return Response.json({ detail: "The brief engine didn't respond in time. Please try again." }, { status: 502 });
  }
}
