"use client";

import { CheckCheck, Copy, GitCompareArrows, Handshake, Loader2, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { scopeCheck } from "@/lib/api";
import { copyText } from "@/lib/format";
import { type Draft, useStore } from "@/lib/store";
import type { ScopeFlag, ScopeKind, Tone } from "@/lib/types";

// colours follow the brief's own: red = not agreed, amber = changed, green = already agreed; words carry the meaning too
const GROUPS: { kind: ScopeKind; title: string; hint: string; tone: string }[] = [
  { kind: "new_work", title: "New work", hint: "Not in the agreed brief.", tone: "border-l-gap-ink" },
  { kind: "change", title: "Changed", hint: "Different from what was agreed.", tone: "border-l-vague-ink" },
  { kind: "removal", title: "Removed", hint: "Agreed before; the client wants it dropped.", tone: "border-l-vague-ink" },
  { kind: "unclear_ask", title: "Sounds like an add-on", hint: "Check this before saying yes.", tone: "border-l-vague-ink" },
  { kind: "in_scope", title: "Already agreed", hint: "No change needed.", tone: "border-l-ok-ink" },
];
const TONES: { key: Tone; label: string }[] = [
  { key: "friendly", label: "Friendly" },
  { key: "formal", label: "Formal" },
  { key: "hinglish", label: "Hinglish" },
];
const day = (ts: number) => new Date(ts).toLocaleDateString("en-IN", { day: "numeric", month: "short" });

function Flag({ f }: { f: ScopeFlag }) {
  return (
    <li className="rounded-lg bg-background/50 px-3 py-2 text-sm">
      {f.kind === "change" && f.old_value ? (
        <p>
          <span className="font-semibold">{f.field_label}:</span> <s className="text-muted-foreground">{f.old_value}</s> → <b>{f.value}</b>
        </p>
      ) : f.kind === "unclear_ask" ? null : (
        <p>
          <span className="font-semibold">{f.field_label ? `${f.field_label}: ` : ""}</span>
          {f.value.replace(/^(?:Not needed|Drop|Used on|Pages):\s*/i, "")}
        </p>
      )}
      <p className="client-voice text-muted-foreground">“{f.quote.text}”</p>
      {f.kind === "change" && f.old_quote ? <p className="text-xs text-muted-foreground">Agreed as: “{f.old_quote}”</p> : null}
    </li>
  );
}

export function ScopePanel({ draft, onAccept }: { draft: Draft; onAccept: (message: string) => Promise<boolean> }) {
  const markAgreed = useStore((s) => s.markAgreed);
  const setScopeCheck = useStore((s) => s.setScopeCheck);
  const [message, setMessage] = useState(draft.scopeCheck?.message ?? "");
  const [busy, setBusy] = useState(false);
  const [tone, setTone] = useState<Tone>("friendly");
  const agreed = draft.agreed;
  const result = draft.scopeCheck?.result;

  if (!agreed) {
    return (
      <div className="glass-strong rounded-2xl p-5">
        <div className="flex items-start gap-3">
          <Handshake className="mt-0.5 size-5 shrink-0" />
          <div>
            <h2 className="font-semibold">Agree the brief, then guard it</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Once the client says yes to this brief, mark it as agreed. Every later message can then be checked against it: what is new
              work, what changed, and what was already agreed, each with the client’s own words, plus a polite change-request message.
            </p>
            <Button className="mt-3" onClick={() => markAgreed("Brief agreed with the client")}>
              <ShieldCheck /> Mark brief as agreed
            </Button>
          </div>
        </div>
      </div>
    );
  }

  async function run() {
    if (!agreed || !message.trim()) return;
    setBusy(true);
    try {
      const r = await scopeCheck(agreed, message.trim(), day(agreed.at));
      setScopeCheck({ at: Date.now(), message: message.trim(), result: r });
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Couldn't check the message.");
    } finally {
      setBusy(false);
    }
  }

  async function accept() {
    if (!result) return;
    setBusy(true);
    try {
      if (await onAccept(result.message)) {
        useStore.getState().markAgreed(`Accepted: “${result.message.slice(0, 80)}${result.message.length > 80 ? "…" : ""}”`);
        setMessage("");
        toast.success("Added to the brief. This is now the agreed version.");
      }
    } finally {
      setBusy(false);
    }
  }

  const s = result?.summary;
  const needsTalk = s ? s.new_work + s.changes + s.removals + s.unclear_asks > 0 : false;

  return (
    <div className="glass-strong space-y-4 rounded-2xl p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="inline-flex items-center gap-2 text-sm">
          <ShieldCheck className="size-4 text-ok-ink" />
          <span>
            <b>Agreed v{agreed.version}</b> on {day(agreed.at)}. New messages are checked against this version.
          </span>
        </p>
      </div>

      <label className="block text-sm font-medium" htmlFor="scope-msg">
        The client’s new message
      </label>
      <textarea
        id="scope-msg"
        value={message}
        onChange={(e) => setMessage(e.target.value)}
        onKeyDown={(e) => {
          if ((e.ctrlKey || e.metaKey) && e.key === "Enter") run();
        }}
        maxLength={8000}
        placeholder="e.g. “One small thing, can you also add a blog?”"
        className="client-voice min-h-24 w-full rounded-xl border border-border bg-background/60 px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-ring"
      />
      <Button onClick={run} disabled={busy || !message.trim()}>
        {busy ? <Loader2 className="animate-spin" /> : <GitCompareArrows />} Check against the agreed brief
      </Button>

      {result ? (
        <div className="space-y-3" aria-live="polite">
          <p className="text-sm">
            {needsTalk ? (
              <>
                <b className="text-gap-ink">{s!.new_work} new</b>, <b className="text-vague-ink">{s!.changes} changed</b>,{" "}
                <b className="text-vague-ink">{s!.removals} removed</b>, <b className="text-ok-ink">{s!.in_scope} already agreed</b>
              </>
            ) : (
              <b className="text-ok-ink">Nothing here changes the agreed scope.</b>
            )}
          </p>
          {GROUPS.map((g) => {
            const list = result.flags.filter((f) => f.kind === g.kind);
            if (!list.length) return null;
            return (
              <section key={g.kind} className={`rounded-xl border border-border border-l-4 ${g.tone} p-3`}>
                <h3 className="text-sm font-semibold">
                  {g.title} <span className="font-normal text-muted-foreground">· {g.hint}</span>
                </h3>
                <ul className="mt-2 space-y-1.5">
                  {list.map((f, i) => (
                    <Flag key={i} f={f} />
                  ))}
                </ul>
              </section>
            );
          })}

          <section className="rounded-xl border border-border p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-semibold">{needsTalk ? "Change request to send" : "Reply to send"}</h3>
              <div role="radiogroup" aria-label="Tone" className="inline-flex rounded-lg bg-muted p-0.5">
                {TONES.map((t) => (
                  <button
                    key={t.key}
                    role="radio"
                    aria-checked={tone === t.key}
                    onClick={() => setTone(t.key)}
                    className={`rounded-md px-2.5 py-0.5 text-xs font-medium ${tone === t.key ? "bg-card shadow-sm" : "text-muted-foreground"}`}
                  >
                    {t.label}
                  </button>
                ))}
              </div>
            </div>
            <pre className="mt-2 whitespace-pre-wrap rounded-lg bg-background/60 p-3 font-sans text-sm">{result.draft[tone]}</pre>
            <p className="mt-1 text-xs text-muted-foreground">Fill in [extra cost] and [extra days] before sending. BriefReady never guesses a price.</p>
            <div className="mt-2 flex flex-wrap gap-2">
              <Button size="sm" onClick={async () => (await copyText(result.draft[tone])) && toast.success("Copied. Paste it into WhatsApp or email.")}>
                <Copy /> Copy message
              </Button>
              {needsTalk ? (
                <Button size="sm" variant="outline" onClick={accept} disabled={busy}>
                  <CheckCheck /> Client agreed: add to brief (v{agreed.version + 1})
                </Button>
              ) : null}
            </div>
          </section>
        </div>
      ) : null}

      {(draft.agreedHistory?.length ?? 0) > 1 ? (
        <section>
          <h3 className="text-sm font-semibold">Versions</h3>
          <ol className="mt-1 space-y-0.5 text-sm text-muted-foreground">
            {draft.agreedHistory!.map((h) => (
              <li key={h.version}>
                <b className="text-foreground">v{h.version}</b> · {day(h.at)} · {h.reason}
              </li>
            ))}
          </ol>
        </section>
      ) : null}
    </div>
  );
}
