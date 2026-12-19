import { useStore } from "./store";
import type { Agreed, AnalyzeResponse, Item, ScopeCheckResponse } from "./types";

/** The freelancer's usual questions travel with every request (nothing is stored on the server). */
const custom = () => useStore.getState().usual;

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

const RETRY_AFTER = 9_000;
const GIVE_UP_AFTER = 40_000;

/**
 * POST once, and once more if nothing came back after 9 seconds; the first answer wins.
 * A request lost on a poor connection would otherwise leave the page waiting forever.
 * Safe to repeat: the engine stores nothing.
 */
async function send(path: string, body: string): Promise<{ ok: boolean; status: number; text: string }> {
  const ctl = new AbortController();
  const attempt = async () => {
    const res = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body, signal: ctl.signal });
    return { ok: res.ok, status: res.status, text: await res.text() };
  };
  const first = attempt();
  let retry: ReturnType<typeof setTimeout> | undefined;
  const second = new Promise<Awaited<typeof first>>((resolve) => {
    retry = setTimeout(() => attempt().then(resolve, () => {}), RETRY_AFTER);
  });
  const limit = setTimeout(() => ctl.abort(), GIVE_UP_AFTER);
  try {
    return await Promise.race([first, second]);
  } finally {
    clearTimeout(retry);
    clearTimeout(limit);
    first.catch(() => {});
    ctl.abort();
  }
}

async function post<T>(path: string, body: unknown): Promise<T> {
  let res: Awaited<ReturnType<typeof send>>;
  try {
    res = await send(path, JSON.stringify(body));
  } catch {
    throw new ApiError("Can't reach the brief engine. Check your connection and try again.", 0);
  }
  if (!res.ok) {
    let msg = `The brief engine returned an error (${res.status}).`;
    try {
      const j = JSON.parse(res.text);
      if (typeof j.detail === "string") msg = j.detail;
      else if (Array.isArray(j.detail) && j.detail[0]?.msg) msg = j.detail[0].msg;
    } catch {}
    if (res.status === 422 && msg.includes("8000")) msg = "That request is too long. Paste up to 8,000 characters.";
    throw new ApiError(msg, res.status);
  }
  return JSON.parse(res.text) as T;
}
export function analyze(text: string, projectType?: string) {
  return post<AnalyzeResponse>("/api/analyze", { text, project_type: projectType ?? null, custom: custom() });
}

export function recompose(request: string, projectType: string, items: Item[], replies: string[] = []) {
  return post<AnalyzeResponse>("/api/recompose", { request, project_type: projectType, items, replies, custom: custom() });
}

export interface QuestionRef {
  field: string | null;
  quote: string | null;
  text: string;
}

export interface GraphDecision {
  key: string;
  label: string;
  why: string;
  impact: number;
  depends_on: string[];
  blocks: string[];
  deliverable: string | null;
}

export interface DecisionGraph {
  project_type: string;
  label: string;
  source: "neo4j" | "bundled";
  decisions: GraphDecision[];
}

const graphCache = new Map<string, Promise<DecisionGraph>>();

/** The decisions this kind of project needs, with their dependencies. Cached per type for the session. */
export function decisionGraph(projectType: string): Promise<DecisionGraph> {
  let p = graphCache.get(projectType);
  if (!p) {
    p = fetch(`/api/graph/${encodeURIComponent(projectType)}`).then((r) => {
      if (!r.ok) throw new ApiError("Couldn't load the decision map.", r.status);
      return r.json() as Promise<DecisionGraph>;
    });
    p.catch(() => graphCache.delete(projectType));
    graphCache.set(projectType, p);
  }
  return p;
}

/** The brief is agreed and the client sent something new: what is new work, what changed, what was already agreed. */
export function scopeCheck(agreed: Agreed, message: string, agreedOn: string) {
  return post<ScopeCheckResponse>("/api/scope-check", {
    request: agreed.request,
    project_type: agreed.projectType,
    items: agreed.items,
    replies: agreed.replies,
    message,
    agreed_on: agreedOn,
  });
}

/** Fold the client's latest reply into the findings. `questions` are in the order they were sent. */
export function reply(request: string, projectType: string, items: Item[], replies: string[], text: string, questions: QuestionRef[]) {
  return post<AnalyzeResponse>("/api/reply", { request, project_type: projectType, items, replies, reply: text, questions, custom: custom() });
}
