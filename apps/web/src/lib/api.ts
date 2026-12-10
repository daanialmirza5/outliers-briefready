import type { AnalyzeResponse, Item } from "./types";

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

async function post<T>(path: string, body: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Can't reach the brief engine. Check your connection and try again.", 0);
  }
  if (!res.ok) {
    let msg = `The brief engine returned an error (${res.status}).`;
    try {
      const j = await res.json();
      if (typeof j.detail === "string") msg = j.detail;
      else if (Array.isArray(j.detail) && j.detail[0]?.msg) msg = j.detail[0].msg;
    } catch {}
    if (res.status === 422 && msg.includes("8000")) msg = "That request is too long. Paste up to 8,000 characters.";
    throw new ApiError(msg, res.status);
  }
  return res.json() as Promise<T>;
}

export function analyze(text: string, projectType?: string) {
  return post<AnalyzeResponse>("/api/analyze", { text, project_type: projectType ?? null });
}

export function recompose(request: string, projectType: string, items: Item[]) {
  return post<AnalyzeResponse>("/api/recompose", { request, project_type: projectType, items });
}
