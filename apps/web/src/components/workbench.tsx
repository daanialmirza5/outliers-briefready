"use client";

import { Command, FilePlus2, FolderOpen, HelpCircle } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { AboutDialog } from "@/components/about-dialog";
import { Analyzing } from "@/components/analyzing";
import { CommandPalette } from "@/components/command-palette";
import { Composer } from "@/components/composer";
import { DraftsSheet } from "@/components/drafts-sheet";
import { InstallButton } from "@/components/install-button";
import { Logo } from "@/components/logo";
import { Review } from "@/components/review/review";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { analyze } from "@/lib/api";
import { parseChat } from "@/lib/chat";
import { ImportError, readFileText } from "@/lib/import-file";
import { sharedFromUrl, takeSharedPayload } from "@/lib/shared-text";
import { useStore } from "@/lib/store";

const MIN_TRACKER_MS = 1150; // long enough to read the pipeline steps

export function Workbench() {
  const [hydrated, setHydrated] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [about, setAbout] = useState(false);
  const [drafts, setDrafts] = useState(false);
  const [palette, setPalette] = useState(false);
  const received = useRef(false);
  const current = useStore((s) => s.current);
  const loadResult = useStore((s) => s.loadResult);
  const newRequest = useStore((s) => s.newRequest);
  const setInput = useStore((s) => s.setInput);

  useEffect(() => {
    if (useStore.persist.hasHydrated()) setHydrated(true);
    return useStore.persist.onFinishHydration(() => setHydrated(true));
  }, []);

  // a message or file shared into the installed app (WhatsApp, Gmail…), or /?text=…
  useEffect(() => {
    if (!hydrated || received.current) return;
    received.current = true;
    const q = new URLSearchParams(window.location.search);
    const fromUrl = sharedFromUrl(q);
    const fromWorker = q.get("shared") === "1";
    if (!fromUrl && !fromWorker) return;
    window.history.replaceState(null, "", "/");
    (async () => {
      let text = fromUrl;
      let file: File | null = null;
      if (fromWorker && "caches" in window) {
        const got = await takeSharedPayload().catch(() => null);
        text = got?.text ?? text;
        file = got?.file ?? null;
      }
      if (file) {
        try {
          text = await readFileText(file); // a shared file wins over its caption
        } catch (e) {
          toast.error(e instanceof ImportError ? e.message : "Couldn't read the shared file. Paste the client's message instead.");
        }
      }
      if (!text) {
        toast.error("Nothing to read in what was shared. Paste the client's message instead.");
        return;
      }
      newRequest();
      setInput(text);
      setError(null);
      toast.success(file ? `Read ${file.name}` : "Message received", {
        description: parseChat(text)
          ? "It's a chat: choose who the client is, below the message."
          : "Check it, then review it. Nothing has left your phone.",
      });
    })();
  }, [hydrated, newRequest, setInput]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPalette((p) => !p);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const run = useCallback(
    async (text: string, type?: string) => {
      setError(null);
      setBusy(text);
      const t0 = performance.now();
      try {
        const res = await analyze(text, type);
        const wait = MIN_TRACKER_MS - (performance.now() - t0);
        if (wait > 0) await new Promise((r) => setTimeout(r, wait));
        loadResult(res);
        window.scrollTo({ top: 0 });
      } catch (e) {
        const msg = e instanceof Error ? e.message : "Something went wrong. Please try again.";
        setError(msg);
        toast.error(msg);
      } finally {
        setBusy(null);
      }
    },
    [loadResult],
  );

  const startNew = () => {
    newRequest();
    setError(null);
  };

  return (
    <div className="min-h-dvh">
      <header className="sticky top-0 z-30 border-b border-border bg-background/90 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-[1500px] items-center gap-2 px-4 sm:px-6">
          <button onClick={startNew} className="flex items-center gap-2.5 rounded-md pr-2" aria-label="BriefReady, start a new request">
            <Logo />
            <span className="text-lg font-bold tracking-tight">BriefReady</span>
          </button>
          <nav className="ml-auto flex items-center gap-0.5">
            {/* the saved draft is only known after hydration; rendering it earlier breaks server/client ids */}
            {hydrated && current && !busy && (
              <Button variant="outline" size="sm" onClick={startNew} className="mr-1">
                <FilePlus2 /> New request
              </Button>
            )}
            <InstallButton />
            <Button variant="ghost" size="sm" onClick={() => setDrafts(true)}>
              <FolderOpen /> <span className="hidden sm:inline">Drafts</span>
            </Button>
            <Button variant="ghost" size="sm" onClick={() => setAbout(true)}>
              <HelpCircle /> <span className="hidden sm:inline">How it works</span>
            </Button>
            <Button variant="ghost" size="icon" className="hidden sm:inline-flex" aria-label="Open command palette (Ctrl+K)" onClick={() => setPalette(true)}>
              <Command />
            </Button>
            <ThemeToggle />
          </nav>
        </div>
      </header>

      <main id="main">
        {!hydrated ? (
          <div className="mx-auto max-w-3xl px-5 pt-16" aria-hidden>
            <div className="h-10 w-3/4 animate-pulse rounded-lg bg-muted" />
            <div className="mt-4 h-5 w-2/3 animate-pulse rounded bg-muted" />
            <div className="mt-8 h-48 animate-pulse rounded-xl bg-muted" />
          </div>
        ) : busy ? (
          <Analyzing text={busy} />
        ) : current ? (
          <Review key={current.id} draft={current} onReanalyze={(t, type) => run(t, type)} />
        ) : (
          <Composer busy={false} error={error} onAnalyze={(t) => run(t)} />
        )}
      </main>

      <AboutDialog open={about} onOpenChange={setAbout} />
      <DraftsSheet open={drafts} onOpenChange={setDrafts} />
      <CommandPalette
        open={palette}
        onOpenChange={setPalette}
        onNew={startNew}
        onSample={(t) => {
          setInput(t);
          run(t);
        }}
        onDrafts={() => setDrafts(true)}
        onAbout={() => setAbout(true)}
      />
    </div>
  );
}
