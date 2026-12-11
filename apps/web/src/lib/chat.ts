/**
 * WhatsApp chats, pasted or exported, turned into just the client's words.
 *
 * Understands the three shapes people actually have:
 *   Android export   12/12/26, 10:01 am - Priya: Need a website
 *   iPhone export    [12/12/26, 10:01:23 AM] Priya: Need a website
 *   Copied messages  [10:01 am, 12/12/2026] Priya: Need a website
 * Lines without a header continue the message above. Names and timestamps are
 * dropped before anything is sent for review.
 */

export interface ChatMessage {
  speaker: string;
  text: string;
}

export interface Speaker {
  name: string;
  messages: number;
  words: number;
}

const SP = "[\\s\\u202f\\u00a0]";
const TIME = `\\d{1,2}[:.]\\d{2}(?:[:.]\\d{2})?(?:${SP}?[ap]\\.?${SP}?m\\.?)?`;
const DATE = "\\d{1,4}[/.-]\\d{1,2}[/.-]\\d{1,4}";
const HEADERS = [
  new RegExp(`^\\u200e?(?:${DATE}),?${SP}+(?:${TIME})${SP}*[-–]${SP}*([^:\\n]{1,40}?):${SP}?(.*)$`, "i"),
  new RegExp(`^\\u200e?\\[(?:${DATE}),?${SP}+(?:${TIME})\\]${SP}*([^:\\n]{1,40}?):${SP}?(.*)$`, "i"),
  new RegExp(`^\\u200e?\\[(?:${TIME}),?${SP}+(?:${DATE})\\]${SP}*([^:\\n]{1,40}?):${SP}?(.*)$`, "i"),
];
const SYSTEM = new RegExp(`^\\u200e?\\[?(?:${DATE}|${TIME}),?${SP}+(?:${TIME}|${DATE})\\]?${SP}*(?:[-–]${SP}*)?[^:]*$`, "i");
const NOISE =
  /^\u200e?(?:<media omitted>|<attached: [^>]*>|(?:image|video|audio|sticker|gif|document) omitted|this message was deleted|you deleted this message|missed (?:voice|video) call|null|‎?<this message was edited>)$/i;
const EDITED = /\s*<this message was edited>\s*$/i;

function header(line: string): ChatMessage | null {
  for (const rx of HEADERS) {
    const m = line.match(rx);
    if (m) return { speaker: m[1].trim(), text: m[2] };
  }
  return null;
}

/** The messages in a chat, or null if the text is not a chat (at least two headed messages, starting with one). */
export function parseChat(text: string): ChatMessage[] | null {
  const lines = text.replace(/\r\n?/g, "\n").split("\n");
  const firstLine = lines.find((l) => l.trim());
  if (!firstLine || (!header(firstLine) && !SYSTEM.test(firstLine))) return null;
  const out: ChatMessage[] = [];
  for (const line of lines) {
    const h = header(line);
    if (h) out.push(h);
    else if (SYSTEM.test(line)) continue; // "Messages are end-to-end encrypted", "Priya created group"
    else if (out.length && line.trim()) out[out.length - 1].text += "\n" + line;
  }
  const clean = out
    .map((m) => ({ speaker: m.speaker, text: m.text.replace(EDITED, "").trim() }))
    .filter((m) => m.text && !NOISE.test(m.text));
  return out.length >= 2 ? clean : null;
}

export function speakers(messages: ChatMessage[]): Speaker[] {
  const by = new Map<string, Speaker>();
  for (const m of messages) {
    const s = by.get(m.speaker) ?? { name: m.speaker, messages: 0, words: 0 };
    s.messages += 1;
    s.words += m.text.split(/\s+/).filter(Boolean).length;
    by.set(m.speaker, s);
  }
  return [...by.values()];
}

/** One speaker's messages, newest kept if they don't all fit. */
export function messagesFrom(messages: ChatMessage[], speaker: string, max: number): { text: string; kept: number; total: number } {
  const mine = messages.filter((m) => m.speaker === speaker).map((m) => m.text);
  const kept: string[] = [];
  let len = 0;
  for (let i = mine.length - 1; i >= 0; i--) {
    if (len + mine[i].length + 1 > max) break;
    kept.unshift(mine[i]);
    len += mine[i].length + 1;
  }
  return { text: kept.join("\n"), kept: kept.length, total: mine.length };
}
