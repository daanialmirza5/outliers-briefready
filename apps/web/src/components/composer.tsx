"use client";

import { Coffee, Dumbbell, FileUp, Loader2, MessageCircle, Palette, ShieldCheck, Users } from "lucide-react";
import { motion } from "motion/react";
import { useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { GlassSlips } from "@/components/glass-slips";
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
    <section className="mx-auto w-full max-w-6xl px-5 pt-8 pb-20 sm:pt-14">
      <div className="grid items-center gap-8 md:grid-cols-[minmax(0,1fr)_350px] md:gap-12">
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, ease: [0.2, 0.8, 0.2, 1] }}>
          <h1 className="text-[2.15rem] leading-[1.08] font-bold tracking-[-0.025em] text-balance sm:text-[2.95rem]">
            See what the client <span className="hl hl-ok cursor-default">actually said</span>, what&apos;s{" "}
            <span className="hl hl-vague cursor-default">vague</span> and what&apos;s{" "}
            <span className="rounded-lg px-1.5 gap-slot text-gap-ink">missing</span>.
          </h1>
          <p className="mt-5 max-w-[54ch] text-[1.08rem] leading-relaxed text-muted-foreground">
            Paste the message you got on WhatsApp, email or a call note, or import the chat. You get a draft brief, a
            checklist and the questions to send back, every line backed by the client&apos;s own words.
          </p>
        </motion.div>
        <GlassSlips className="mx-auto hidden md:block" />
      </div>

      <form
        className="mt-10"
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
      >
        <label htmlFor="request" className="mb-2.5 ml-1 block text-sm font-semibold">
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
          className={`glass-strong rounded-[1.4rem] transition-[box-shadow] focus-within:ring-4 focus-within:ring-ring/15 ${
            dragging ? "ring-4 ring-ring/30" : ""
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
            className="client-voice block min-h-44 w-full resize-y rounded-t-[1.4rem] bg-transparent px-5 pt-5 pb-2 text-[1.12rem] leading-relaxed outline-none focus-visible:outline-none placeholder:text-muted-foreground/70"
            aria-describedby="request-hint"
          />
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border/70 px-3.5 py-3">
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
              <Button type="submit" size="lg" disabled={!input.trim() || busy || input.length > MAX} className="h-10 rounded-xl px-5 text-[0.95rem]">
                {busy ? <Loader2 className="animate-spin" /> : null}
                {busy ? "Reviewing…" : "Review request"}
              </Button>
            </div>
          </div>
        </div>
        {chat && people.length > 1 ? (
          <motion.div
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass mt-3 rounded-2xl px-4 py-3"
            role="group"
            aria-labelledby="chat-who"
          >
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
                  className="rounded-full border border-border bg-card px-3.5 py-1 text-sm font-medium transition-colors hover:border-primary/40 hover:bg-accent"
                >
                  {p.name} <span className="text-muted-foreground tabular-nums">· {p.messages} message{p.messages === 1 ? "" : "s"}</span>
                </button>
              ))}
            </div>
            <p className="mt-2 text-xs text-muted-foreground">Only that person&apos;s messages are kept. Names and times are removed before review.</p>
          </motion.div>
        ) : null}
        {error ? (
          <p role="alert" className="mt-3 rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {error}
          </p>
        ) : null}
      </form>

      <div className="mt-7 ml-1">
        <p className="mb-2.5 text-sm text-muted-foreground">No message handy? Try one of these written examples:</p>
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
                className="glass inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition-[translate,background-color] hover:-translate-y-px hover:bg-card disabled:opacity-50"
              >
                <Icon className="size-4 text-primary" />
                {s.title}
              </button>
            );
          })}
        </div>
      </div>

      <ol className="glass mt-14 grid gap-5 rounded-3xl px-6 py-5 sm:grid-cols-3 sm:gap-0 sm:divide-x sm:divide-border/70 sm:px-0">
        {[
          ["Paste", "Drop in the client's message as it is. Hinglish is fine."],
          ["Review", "Check what's confirmed, vague or missing. Fix anything with a click."],
          ["Send", "Copy the brief, and send the questions straight to WhatsApp."],
        ].map(([t, d], i) => (
          <li key={t} className="flex gap-3 sm:px-6">
            <span className="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-primary text-xs font-bold text-primary-foreground shadow-[inset_0_1px_0_rgb(255_255_255/0.3)]">{i + 1}</span>
            <div>
              <div className="font-semibold">{t}</div>
              <p className="text-sm text-muted-foreground">{d}</p>
            </div>
          </li>
        ))}
      </ol>

      <footer className="mt-10 flex flex-col items-center justify-between gap-2 px-1 text-sm text-muted-foreground sm:flex-row">
        <p>
          <ShieldCheck className="mr-1.5 inline size-4 -translate-y-px" />
          Works without an account. Your drafts stay in this browser.
        </p>
        <p>
          Made by Team Outliers.{" "}
          <a
            href="https://github.com/daanialmirza5/outliers-briefready"
            target="_blank"
            rel="noreferrer"
            className="font-medium text-foreground underline decoration-border underline-offset-4 transition-colors hover:decoration-primary"
          >
            Source code
          </a>
        </p>
      </footer>
    </section>
  );
}
