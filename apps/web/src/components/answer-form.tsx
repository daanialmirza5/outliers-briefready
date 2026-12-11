"use client";

import { Check, Copy, Send } from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { AutoTextarea } from "@/components/auto-textarea";
import { Logo } from "@/components/logo";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { type AnswerFormData, answersMessage, readAnswerForm } from "@/lib/answer";
import { copyText } from "@/lib/format";

const NOT_SURE = "Not sure yet";

interface Answer {
  picked: string[];
  typed: string;
}

const valueOf = (a: Answer) => [...a.picked, a.typed.trim()].filter(Boolean).join(", ");

/** The page a client opens from the answer link: tap or type, then send the answers back on WhatsApp. */
export function AnswerForm() {
  const [form, setForm] = useState<AnswerFormData | null | undefined>(undefined);
  const [answers, setAnswers] = useState<Answer[]>([]);

  useEffect(() => {
    const read = () => {
      const f = readAnswerForm(window.location.hash);
      setForm(f);
      setAnswers(f ? f.qs.map(() => ({ picked: [], typed: "" })) : []);
    };
    read();
    window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, []);

  useEffect(() => {
    // keep focused and scrolled-to controls clear of the fixed answer bar
    const root = document.documentElement;
    root.style.scrollPaddingBottom = "6rem";
    return () => {
      root.style.scrollPaddingBottom = "";
    };
  }, []);

  useEffect(() => {
    if (form) document.title = form.title ? `${form.title} | A few questions` : "A few questions about your project";
  }, [form]);

  const values = useMemo(() => answers.map(valueOf), [answers]);
  const done = values.filter(Boolean).length;
  const message = answersMessage(values);

  const set = (i: number, patch: Partial<Answer>) => setAnswers((all) => all.map((a, j) => (j === i ? { ...a, ...patch } : a)));
  const toggle = (i: number, opt: string, multi: boolean) => {
    const a = answers[i];
    const on = a.picked.includes(opt);
    if (opt === NOT_SURE) return set(i, { picked: on ? [] : [NOT_SURE], typed: "" });
    const rest = a.picked.filter((p) => p !== NOT_SURE);
    set(i, { picked: multi ? (on ? rest.filter((p) => p !== opt) : [...rest, opt]) : on ? [] : [opt] });
  };

  return (
    <div className="min-h-dvh">
      <header className="glass-strong sticky top-0 z-20 rounded-b-2xl border-t-0">
        <div className="mx-auto flex h-14 max-w-2xl items-center justify-between gap-3 px-4 sm:px-6">
          <span className="flex items-center gap-2 font-bold tracking-tight">
            <Logo /> BriefReady
          </span>
          <ThemeToggle />
        </div>
      </header>

      <main className="mx-auto max-w-2xl px-4 pt-8 pb-40 sm:px-6">
        {form === undefined ? (
          <div className="h-96 animate-pulse rounded-xl bg-muted" />
        ) : form === null ? (
          <div className="mx-auto max-w-lg py-16 text-center">
            <h1 className="text-2xl font-bold tracking-tight">This answer link is incomplete</h1>
            <p className="mt-3 text-muted-foreground">
              The questions travel inside the link itself, so a link that was cut short can&apos;t be opened. Ask the sender to send
              the whole link again.
            </p>
          </div>
        ) : (
          <>
            <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
              {form.title ? <>A few questions about your {form.title.replace(/^(\w)/, (c) => c.toLowerCase())}</> : "A few questions about your project"}
            </h1>
            <p className="mt-2 text-muted-foreground">
              Tap an answer or type your own, and skip anything you haven&apos;t decided. When you&apos;re done, send your answers on
              WhatsApp. Nothing is saved on this page.
            </p>

            <ol className="mt-7 flex flex-col gap-4">
              {form.qs.map((q, i) => {
                const a = answers[i] ?? { picked: [], typed: "" };
                const answered = Boolean(valueOf(a));
                return (
                  <li key={i} className="glass-strong rounded-2xl p-4 sm:p-5">
                    <div className="flex items-start gap-3">
                      <span
                        aria-hidden
                        className={`mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full text-xs font-bold tabular-nums ${
                          answered ? "bg-ok text-ok-ink" : "bg-muted text-muted-foreground"
                        }`}
                      >
                        {answered ? <Check className="size-3.5" /> : i + 1}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p id={`q-${i}`} className="text-[1.02rem] leading-relaxed font-medium">
                          {q.t}
                        </p>
                        {q.m && q.o.length > 0 && <p className="mt-0.5 text-xs text-muted-foreground">Pick all that apply.</p>}
                        <div role="group" aria-labelledby={`q-${i}`} className="mt-3 flex flex-wrap gap-2">
                          {[...q.o, NOT_SURE].map((opt) => {
                            const on = a.picked.includes(opt);
                            return (
                              <button
                                key={opt}
                                type="button"
                                aria-pressed={on}
                                onClick={() => toggle(i, opt, q.m)}
                                className={`min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors ${
                                  on
                                    ? "border-primary bg-primary text-primary-foreground shadow-[inset_0_1px_0_rgb(255_255_255/0.3),0_6px_14px_-8px_var(--primary)]"
                                    : opt === NOT_SURE
                                      ? "border-dashed border-border text-muted-foreground hover:border-foreground/40"
                                      : "border-border bg-card hover:border-primary/40 hover:bg-accent"
                                }`}
                              >
                                {opt}
                              </button>
                            );
                          })}
                        </div>
                        <AutoTextarea
                          aria-label={`Your answer to question ${i + 1}`}
                          placeholder={q.o.length ? "Or type your answer" : "Type your answer"}
                          value={a.typed}
                          maxLength={400}
                          onChange={(e) => set(i, { typed: e.target.value, picked: a.picked.filter((p) => p !== NOT_SURE) })}
                          className="mt-3 w-full resize-none overflow-hidden rounded-xl border border-input bg-card px-3.5 py-2.5 text-[0.97rem] outline-none focus:border-ring focus:ring-2 focus:ring-ring/20"
                        />
                      </div>
                    </div>
                  </li>
                );
              })}
            </ol>
            <p className="mt-6 text-sm text-muted-foreground">
              Made with <Link href="/" className="font-medium text-foreground underline underline-offset-2">BriefReady</Link>. The link
              carries the questions itself; your answers go only where you send them.
            </p>
          </>
        )}
      </main>

      {form ? (
        <div className="glass-strong fixed inset-x-0 bottom-0 z-20 rounded-t-3xl border-b-0">
          <div className="mx-auto flex max-w-2xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
            <p className="text-sm text-muted-foreground" aria-live="polite">
              <span className="font-semibold text-foreground tabular-nums">{done}</span> of {form.qs.length} answered
            </p>
            <div className="flex gap-2">
              <Button
                variant="outline"
                disabled={!done}
                onClick={async () => {
                  if (await copyText(message)) toast.success("Answers copied. Paste them in your chat with the sender.");
                  else toast.error("Couldn't copy. Select the text and copy it manually.");
                }}
              >
                <Copy /> Copy
              </Button>
              <Button
                disabled={!done}
                onClick={() => window.open(`https://wa.me/?text=${encodeURIComponent(message)}`, "_blank", "noopener,noreferrer")}
              >
                <Send /> Send on WhatsApp
              </Button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
