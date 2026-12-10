import { compressToEncodedURIComponent, decompressFromEncodedURIComponent } from "lz-string";

/**
 * A share link carries the brief itself in the URL fragment (#b=...).
 * Fragments are never sent to a server, so nothing is stored or logged anywhere.
 */
export interface SharedBrief {
  v: 1;
  title: string;
  html: string;
  at: number;
}

const MAX_HTML = 200_000;

export function shareUrl(title: string, html: string): string {
  const data: SharedBrief = { v: 1, title, html, at: Date.now() };
  return `${window.location.origin}/share#b=${compressToEncodedURIComponent(JSON.stringify(data))}`;
}

export function readShare(hash: string): SharedBrief | null {
  try {
    const m = hash.match(/[#&]b=([^&]+)/);
    if (!m) return null;
    const raw = decompressFromEncodedURIComponent(m[1]);
    if (!raw) return null;
    const j = JSON.parse(raw);
    if (j?.v !== 1 || typeof j.title !== "string" || typeof j.html !== "string") return null;
    return { v: 1, title: j.title.slice(0, 200), html: j.html.slice(0, MAX_HTML), at: Number(j.at) || 0 };
  } catch {
    return null;
  }
}
