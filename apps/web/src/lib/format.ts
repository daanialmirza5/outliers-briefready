import type { AnalyzeResponse, Tone, UIChecklistItem, UIQuestion } from "./types";

const TBC = "To be confirmed";

function esc(s: string): string {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

/** Render one brief line, turning "To be confirmed" into a highlighter mark. */
function lineHtml(line: string): string {
  const i = line.indexOf(": ");
  const label = i > 0 ? line.slice(0, i) : "";
  const value = i > 0 ? line.slice(i + 2) : line;
  const v = value === TBC ? `<mark>${TBC}</mark>` : esc(value);
  return label ? `<strong>${esc(label)}:</strong> ${v}` : v;
}

export function briefToHtml(res: AnalyzeResponse, questions: UIQuestion[], tone: Tone): string {
  const parts: string[] = [];
  parts.push(`<h1>Project brief: ${esc(res.brief.title)}</h1>`);
  parts.push(`<p><em>Only details the client actually stated are filled in. Everything else is marked “${TBC}”.</em></p>`);
  for (const s of res.brief.sections) {
    parts.push(`<h2>${esc(s.title)}</h2>`);
    parts.push(`<ul>${s.lines.map((l) => `<li><p>${lineHtml(l)}</p></li>`).join("")}</ul>`);
  }
  if (questions.length) {
    parts.push(`<h2>Questions for the client</h2>`);
    parts.push(`<ol>${questions.map((q) => `<li><p>${esc(q.text[tone] || q.text.friendly)}</p></li>`).join("")}</ol>`);
  }
  parts.push(`<h2>Original request</h2>`);
  const quoteBlock = (text: string) => `<blockquote>${text.split(/\n+/).map((p) => `<p>${esc(p)}</p>`).join("")}</blockquote>`;
  parts.push(quoteBlock(res.request));
  (res.replies ?? []).forEach((r, i) => {
    parts.push(`<h2>Client reply ${i + 1}</h2>`);
    parts.push(quoteBlock(r));
  });
  return parts.join("");
}

function inlineText(el: Node, md: boolean): string {
  let out = "";
  el.childNodes.forEach((n) => {
    if (n.nodeType === Node.TEXT_NODE) {
      out += n.textContent ?? "";
      return;
    }
    if (!(n instanceof HTMLElement)) return;
    const t = inlineText(n, md);
    const tag = n.tagName.toLowerCase();
    if (tag === "br") out += "\n";
    else if (md && (tag === "strong" || tag === "b")) out += `**${t}**`;
    else if (md && (tag === "em" || tag === "i")) out += `_${t}_`;
    else if (md && (tag === "s" || tag === "del")) out += `~~${t}~~`;
    else if (md && tag === "code") out += "`" + t + "`";
    else out += t;
  });
  return out;
}

/** Serialise brief HTML (from the editor or the generator) to Markdown or plain text. */
export function htmlToText(html: string, md = true): string {
  const doc = new DOMParser().parseFromString(`<div>${html}</div>`, "text/html");
  const root = doc.body.firstElementChild as HTMLElement;
  const out: string[] = [];
  root.childNodes.forEach((n) => {
    if (!(n instanceof HTMLElement)) return;
    const tag = n.tagName.toLowerCase();
    if (/^h[1-6]$/.test(tag)) {
      const text = inlineText(n, false);
      out.push(md ? `${"#".repeat(Number(tag[1]))} ${text}` : tag === "h1" ? text : `\n${text.toUpperCase()}`, "");
    } else if (tag === "p") {
      out.push(inlineText(n, md), "");
    } else if (tag === "ul" || tag === "ol") {
      let i = 1;
      n.querySelectorAll(":scope > li").forEach((li) => {
        const bullet = tag === "ol" ? `${i++}.` : md ? "-" : "•";
        out.push(`${bullet} ${inlineText(li, md).trim()}`);
      });
      out.push("");
    } else if (tag === "blockquote") {
      n.querySelectorAll("p").forEach((p) => out.push(`${md ? "> " : "  "}${inlineText(p, md)}`));
      out.push("");
    } else if (tag === "hr") {
      out.push(md ? "---" : "", "");
    } else {
      out.push(inlineText(n, md), "");
    }
  });
  return out.join("\n").replace(/\n{3,}/g, "\n\n").trim() + "\n";
}
const INTRO: Record<Tone, string> = {
  friendly: "Hi! Thanks for reaching out. Before I send a quote, could you help me with a few quick questions?",
  formal: "Hello, thank you for the details. To prepare an accurate quote, could you please clarify the following:",
  hinglish: "Hi! Details ke liye thanks. Quote bhejne se pehle kuch quick questions:",
};
const OUTRO: Record<Tone, string> = {
  friendly: "Thanks! Once I have these, I'll share a clear quote and timeline.",
  formal: "Thank you. On receipt of these details I will share a detailed quote and timeline.",
  hinglish: "Thanks! Inke answers milte hi main quote aur timeline share kar dunga.",
};

/** WhatsApp-ready message: numbered questions, *bold* for WhatsApp formatting. */
export function questionsMessage(questions: UIQuestion[], tone: Tone, whatsapp = true): string {
  const lines = questions.map((q, i) => `${i + 1}. ${q.text[tone] || q.text.friendly}`);
  const intro = whatsapp ? `*${INTRO[tone]}*` : INTRO[tone];
  return [intro, "", ...lines, "", OUTRO[tone]].join("\n");
}

export function checklistText(items: UIChecklistItem[]): string {
  return items.map((c) => `${c.done ? "[x]" : "[ ]"} ${c.text}${c.status === "needs_confirmation" ? " (needs confirmation)" : ""}`).join("\n");
}

export async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand("copy");
    ta.remove();
    return ok;
  }
}

export function download(filename: string, text: string, type = "text/markdown") {
  const blob = new Blob([text], { type: `${type};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function slug(s: string): string {
  return s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 50) || "brief";
}
