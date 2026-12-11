"use client";

import { Coffee, Dumbbell, FileUp, Loader2, MessageCircle, Palette, Users } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { MicButton } from "@/components/mic-button";
import { Button } from "@/components/ui/button";
import { messagesFrom, parseChat, speakers } from "@/lib/chat";
import { ACCEPT, ImportError, readFileText } from "@/lib/import-file";
import { SAMPLES } from "@/lib/samples";
import { useStore } from "@/lib/store";

const ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  coffee: Coffee,
  dumbbell: Dumbbell,
  palette: Palette,
  message: MessageCircle,
};
const MAX = 8000;

export function Composer({ busy, error, onAnalyze }: { busy: boolean; error: string | null; onAnalyze: (t: string) => void }) {
  const input = useStore((s) => s.input);
  const setInput = useStore((s) => s.setInput);
  const ref = useRef<HTMLTextAreaElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const [reading, setReading] = useState(false);
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    ref.current?.focus();
  }, []);

  // a pasted or imported WhatsApp chat: offer to keep only the client's messages
  const chat = useMemo(() => (input.length > 40 ? parseChat(input) : null), [input]);
  const people = useMemo(() => (chat ? speakers(chat) : []), [chat]);

  const keepOnly = (name: string) => {
    if (!chat) return;
    const r = messagesFrom(chat, name, MAX);
    setInput(r.text);
    toast.success(`Kept ${r.kept} message${r.kept === 1 ? "" : "s"} from ${name}`, {
      description: `${r.kept < r.total ? `The latest ${r.kept} of ${r.total} fit the limit. ` : ""}Names, times and everyone else's messages were removed.`,
    });
    ref.current?.focus();
  };

  const importFile = async (file: File) => {
    setReading(true);
    try {
      const text = await readFileText(file);
      setInput(text);
      const isChat = parseChat(text);
      toast.success(`Read ${file.name}`, {
        description: isChat ? "It's a chat: choose who the client is, below the message." : "Check the text, then review it. The file never left your browser.",
      });
    } catch (e) {
      toast.error(e instanceof ImportError ? e.message : "Couldn't read that file. Paste the client's message instead.");
    } finally {
      setReading(false);
    }
  };

  const submit = () => {
    const t = input.trim();
    if (t && !busy && t.length <= MAX) onAnalyze(t);
  };

  return (
    <section className="mx-auto w-full max-w-3xl px-5 pt-10 pb-16 sm:pt-16">
      <h1 className="text-[2rem] leading-[1.12] font-bold tracking-tight text-balance sm:text-[2.6rem]">
        See what the client <span className="hl hl-ok">actually said</span>, what&apos;s{" "}
        <span className="hl hl-vague">vague</span> and what&apos;s{" "}
        <span className="rounded-md px-1.5 gap-slot text-gap-ink">missing</span>.
      </h1>
      <p className="mt-4 max-w-[60ch] text-lg text-muted-foreground">
        Paste the message you got on WhatsApp, email or a call note, or import a chat export, email, Word or PDF file. You
        get a draft brief, a deliverables checklist and the questions to send back, all based on the client&apos;s own words.
      </p>

      <form
        className="mt-8"
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
      >
        <label htmlFor="request" className="mb-2 block text-sm font-semibold">
          Client&apos;s message
        </label>
        <div
          onDragOver={(e) => {
            if (e.dataTransfer.types.includes("Files")) {
              e.preventDefault();
              setDragging(true);
            }
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            const f = e.dataTransfer.files?.[0];
            setDragging(false);
            if (f) {
              e.preventDefault();
              void importFile(f);
            }
          }}
          className={`rounded-xl border bg-card shadow-[0_1px_0_rgba(26,34,51,0.04)] focus-within:border-ring focus-within:ring-3 focus-within:ring-ring/20 ${
            dragging ? "border-ring ring-3 ring-ring/30" : "border-input"
          }`}
        >
          <textarea
            id="request"
            ref={ref}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
                e.preventDefault();
                submit();
              }
            }}
            rows={7}
            maxLength={200_000}
            placeholder={'e.g. "Hi, need a website for my cafe, something modern. Can you do it quickly? Budget is flexible."'}
            className="client-voice block w-full resize-y rounded-t-xl bg-transparent px-4 pt-4 pb-2 text-[1.08rem] leading-relaxed outline-none placeholder:text-muted-foreground/70"
            aria-describedby="request-hint"
          />
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border px-3 py-2.5">
            <span id="request-hint" className={`text-xs tabular-nums ${input.length > MAX ? "text-destructive font-semibold" : "text-muted-foreground"}`}>
              {input.length > MAX ? `${input.length.toLocaleString()} / ${MAX.toLocaleString()}: please shorten it` : `${input.length.toLocaleString()} characters. Press Ctrl + Enter to review`}
            </span>
            <div className="flex flex-wrap items-center gap-2">
              <input
                ref={fileRef}
                type="file"
                accept={ACCEPT}
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  e.target.value = "";
                  if (f) void importFile(f);
                }}
              />
              <Button
                type="button"
                variant="ghost"
                size="sm"
                disabled={reading || busy}
                onClick={() => fileRef.current?.click()}
                title="WhatsApp chat export, email (.eml), Word or PDF. Read in your browser, never uploaded."
              >
                {reading ? <Loader2 className="animate-spin" /> : <FileUp />} Import
              </Button>
              <MicButton
                onText={(t) => {
                  const cur = useStore.getState().input;
                  setInput(cur ? `${cur.replace(/\s+$/, "")} ${t}` : t);
                }}
              />
              <Button type="submit" size="lg" disabled={!input.trim() || busy || input.length > MAX} className="px-4 text-[0.95rem]">
                {busy ? <Loader2 className="animate-spin" /> : null}
                {busy ? "Reviewing…" : "Review request"}
              </Button>
            </div>
          </div>
        </div>
        {chat && people.length > 1 ? (
          <div className="mt-3 rounded-lg border border-border bg-card px-3 py-2.5" role="group" aria-labelledby="chat-who">
            <p id="chat-who" className="flex items-center gap-1.5 text-sm font-medium">
              <Users className="size-4 text-muted-foreground" />
              This looks like a chat with {chat.length} messages. Who is the client?
            </p>
            <div className="mt-2 flex flex-wrap gap-2">
              {people.map((p) => (
                <button
                  key={p.name}
                  type="button"
                  onClick={() => keepOnly(p.name)}
                  className="rounded-full border border-border bg-background px-3 py-1 text-sm font-medium hover:border-foreground/40 hover:bg-accent"
                >
                  {p.name} <span className="text-muted-foreground tabular-nums">· {p.messages} message{p.messages === 1 ? "" : "s"}</span>
                </button>
              ))}
            </div>
            <p className="mt-2 text-xs text-muted-foreground">Only that person&apos;s messages are kept. Names and times are removed before review.</p>
          </div>
        ) : null}
        {error ? (
          <p role="alert" className="mt-3 rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {error}
          </p>
        ) : null}
      </form>

      <div className="mt-6">
        <p className="mb-2 text-sm text-muted-foreground">No message handy? Try one of these written examples:</p>
        <div className="flex flex-wrap gap-2">
          {SAMPLES.map((s) => {
            const Icon = ICONS[s.emoji] ?? MessageCircle;
            return (
              <button
                key={s.id}
                type="button"
                disabled={busy}
                onClick={() => {
                  setInput(s.text);
                  onAnalyze(s.text);
                }}
                className="inline-flex items-center gap-2 rounded-full border border-border bg-card px-3.5 py-1.5 text-sm font-medium transition-colors hover:border-foreground/30 hover:bg-accent disabled:opacity-50"
              >
                <Icon className="size-4 text-muted-foreground" />
                {s.title}
              </button>
            );
          })}
        </div>
      </div>

      <ol className="mt-12 grid gap-6 border-t border-border pt-8 sm:grid-cols-3">
        {[
          ["Paste", "Drop in the client's message as it is. Hinglish is fine."],
          ["Review", "Check what's confirmed, vague or missing. Fix anything with a click."],
          ["Send", "Copy the brief, and send the questions straight to WhatsApp."],
        ].map(([t, d], i) => (
          <li key={t} className="flex gap-3">
            <span className="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-foreground text-xs font-bold text-background">{i + 1}</span>
            <div>
              <div className="font-semibold">{t}</div>
              <p className="text-sm text-muted-foreground">{d}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
