// BriefReady service worker. It caches no pages: drafts already live in the browser's
// localStorage. It makes the app installable, receives messages and files shared into
// the installed app (Android share sheet), and shows a plain offline page instead of the
// browser's error when there is no network.
const SHARE_CACHE = "briefready-share"; // same name as src/lib/shared-text.ts
const MAX_FILE = 10 * 1024 * 1024;

const OFFLINE = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BriefReady: offline</title>
<body style="font-family:system-ui,sans-serif;background:#f2f4f6;color:#141a24;margin:0;display:grid;place-items:center;min-height:100vh">
<main style="max-width:32rem;padding:2rem">
<h1 style="font-size:1.6rem;margin:0 0 .6rem">You're offline</h1>
<p style="line-height:1.5;color:#5b6472">BriefReady needs a connection to review a request. Your saved drafts are safe in this browser.</p>
<button onclick="location.reload()" style="margin-top:1rem;font:inherit;padding:.6rem 1.1rem;border-radius:.6rem;border:0;background:#2b3fd6;color:#fff">Try again</button>
</main></body></html>`;

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

async function receive(request) {
  try {
    const form = await request.formData();
    const field = (k) => {
      const v = form.get(k);
      return typeof v === "string" ? v.slice(0, 200000) : "";
    };
    const cache = await caches.open(SHARE_CACHE);
    await cache.put(
      "/shared/fields",
      new Response(JSON.stringify({ title: field("title"), text: field("text"), url: field("url") }), {
        headers: { "Content-Type": "application/json" },
      }),
    );
    const file = form.getAll("file").find((f) => typeof f !== "string" && f.size > 0 && f.size <= MAX_FILE);
    if (file) {
      await cache.put(
        "/shared/file",
        new Response(file, {
          headers: { "Content-Type": file.type || "application/octet-stream", "X-Name": encodeURIComponent(file.name || "shared-file") },
        }),
      );
    }
    return Response.redirect("/?shared=1", 303);
  } catch {
    return Response.redirect("/", 303);
  }
}

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method === "POST" && url.origin === self.location.origin && url.pathname === "/receive") {
    e.respondWith(receive(e.request));
    return;
  }
  if (e.request.mode !== "navigate") return;
  e.respondWith(
    fetch(e.request).catch(
      () => new Response(OFFLINE, { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } }),
    ),
  );
});
