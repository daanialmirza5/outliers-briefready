import { compressToEncodedURIComponent, decompressFromEncodedURIComponent } from "lz-string";
import type { Tone, UIQuestion } from "./types";

/**
 * The client's answer link carries the questions in the URL fragment (#a=...).
 * The client taps or types answers and sends them back as a numbered WhatsApp
 * message, which the freelancer pastes into "Client replied". Nothing is stored
 * on a server, and the fragment is never sent to one.
 */
export interface AnswerFormData {
  v: 1;
  title: string;
  qs: { t: string; o: string[]; m: boolean }[];
}

const MAX_Q = 30;
const MAX_TEXT = 600;
const MAX_OPT = 10;
const MAX_OPT_LEN = 80;

/** "For example: A / B / C." repeats the choices the form already shows as buttons. */
const EXAMPLES = /\s*(?:For example|Jaise):?\s[^?]*$/;

export function answerUrl(title: string, questions: UIQuestion[], tone: Tone): string {
  const data: AnswerFormData = {
    v: 1,
    title,
    qs: questions.map((q) => {
      const t = q.text[tone] || q.text.friendly;
      const o = q.options ?? [];
      return { t: o.length ? t.replace(EXAMPLES, "") : t, o, m: Boolean(q.multi) };
    }),
  };
  return `${window.location.origin}/answer#a=${compressToEncodedURIComponent(JSON.stringify(data))}`;
}

const str = (x: unknown, max: number) => (typeof x === "string" ? x.slice(0, max) : "");

export function readAnswerForm(hash: string): AnswerFormData | null {
  try {
    const m = hash.match(/[#&]a=([^&]+)/);
    if (!m) return null;
    const raw = decompressFromEncodedURIComponent(m[1]);
    if (!raw) return null;
    const j = JSON.parse(raw);
    if (j?.v !== 1 || !Array.isArray(j.qs)) return null;
    const qs = (j.qs as unknown[]).slice(0, MAX_Q).map((q) => {
      const r = (q ?? {}) as { t?: unknown; o?: unknown; m?: unknown };
      const o = Array.isArray(r.o) ? r.o.slice(0, MAX_OPT).map((x) => str(x, MAX_OPT_LEN)).filter(Boolean) : [];
      return { t: str(r.t, MAX_TEXT), o, m: r.m === true };
    });
    if (!qs.length || qs.some((q) => !q.t)) return null;
    return { v: 1, title: str(j.title, 200), qs };
  } catch {
    return null;
  }
}

/** The message the client sends back: one numbered line per answered question, as the reply loop expects. */
export function answersMessage(answers: string[]): string {
  const lines = answers.map((a, i) => (a.trim() ? `${i + 1}. ${a.trim().replace(/\s*\n+\s*/g, "; ")}` : "")).filter(Boolean);
  return lines.join("\n");
}
