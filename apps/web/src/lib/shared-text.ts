/**
 * Messages and files arriving through the Android share sheet (app/manifest.ts share_target).
 *
 * The installed app's service worker (public/sw.js) catches the POST to /receive, keeps
 * the shared fields and file in a short-lived cache and opens /?shared=1; the page takes
 * them out here and deletes them. Nothing goes to a server. Without the service worker,
 * app/receive/route.ts forwards the text fields as /?text=… instead.
 */
export const SHARE_CACHE = "briefready-share";

export type SharedFields = { title?: string | null; text?: string | null; url?: string | null };

/** Apps fill these differently: WhatsApp sends only text, a browser sends title + url, some repeat the title. */
export function combineShared(f: SharedFields): string | null {
  const title = (f.title ?? "").trim();
  const text = (f.text ?? "").trim();
  const url = (f.url ?? "").trim();
  const parts: string[] = [];
  if (title && !text.includes(title)) parts.push(title);
  if (text) parts.push(text);
  if (url && !text.includes(url)) parts.push(url);
  const out = parts.join("\n\n").slice(0, 200_000);
  return out || null;
}

export function sharedFromUrl(q: URLSearchParams): string | null {
  return combineShared({ title: q.get("title"), text: q.get("text"), url: q.get("url") });
}

export async function takeSharedPayload(): Promise<{ text: string | null; file: File | null }> {
  const cache = await caches.open(SHARE_CACHE);
  const [f, b] = await Promise.all([cache.match("/shared/fields"), cache.match("/shared/file")]);
  const fields: SharedFields = f ? await f.json().catch(() => ({})) : {};
  let file: File | null = null;
  if (b) {
    const blob = await b.blob();
    const name = decodeURIComponent(b.headers.get("X-Name") ?? "shared-file");
    file = new File([blob], name, { type: blob.type });
  }
  await caches.delete(SHARE_CACHE);
  return { text: combineShared(fields), file };
}
