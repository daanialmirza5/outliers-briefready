"use client";

import { MessageSquareReply, ShieldAlert, ShieldCheck } from "lucide-react";
import { useMemo } from "react";
import { LABELS } from "@/lib/labels";
import type { Item, Meta } from "@/lib/types";

interface Segment {
  start: number;
  end: number;
  ids: string[];
  label: "confirmed" | "unclear" | null;
}

/** Split the request into segments so overlapping quotes can each be highlighted. */
function segments(text: string, items: Item[]): Segment[] {
  const quoted = items.filter((i) => i.quote && i.label !== "missing" && i.quote.end <= text.length);
  const cuts = new Set<number>([0, text.length]);
  quoted.forEach((i) => {
    cuts.add(i.quote!.start);
    cuts.add(i.quote!.end);
  });
  const points = [...cuts].sort((a, b) => a - b);
  const out: Segment[] = [];
  for (let k = 0; k < points.length - 1; k++) {
    const [s, e] = [points[k], points[k + 1]];
    const covering = quoted.filter((i) => i.quote!.start <= s && i.quote!.end >= e);
    const label = covering.some((i) => i.label === "unclear") ? "unclear" : covering.length ? "confirmed" : null;
    out.push({ start: s, end: e, ids: covering.map((i) => i.id), label });
  }
  return out;
}

function Highlighted({
  text,
  items,
  activeId,
  onHover,
  onSelect,
  className,
}: {
  text: string;
  items: Item[];
  activeId: string | null;
  onHover: (id: string | null) => void;
  onSelect: (id: string) => void;
  className: string;
}) {
  const segs = useMemo(() => segments(text, items), [text, items]);
  return (
    <p className={`client-voice whitespace-pre-wrap break-words ${className}`}>
      {segs.map((s) =>
        s.label ? (
          <mark
            key={s.start}
            className={`hl ${LABELS[s.label].hl} text-inherit`}
            data-active={activeId !== null && s.ids.includes(activeId)}
            onMouseEnter={() => onHover(s.ids[0])}
            onMouseLeave={() => onHover(null)}
            onClick={() => onSelect(s.ids[0])}
            onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && (e.preventDefault(), onSelect(s.ids[0]))}
            tabIndex={0}
            role="button"
            aria-label={`${LABELS[s.label].name}: ${text.slice(s.start, s.end)}. Show finding.`}
          >
            {text.slice(s.start, s.end)}
          </mark>
        ) : (
          <span key={s.start}>{text.slice(s.start, s.end)}</span>
        ),
      )}
    </p>
  );
}

const docOf = (i: Item) => i.quote?.doc ?? 0;

export function RequestPane({
  request,
  replies,
  items,
  meta,
  activeId,
  onHover,
  onSelect,
  onReply,
}: {
  request: string;
  replies: string[];
  items: Item[];
  meta: Meta;
  activeId: string | null;
  onHover: (id: string | null) => void;
  onSelect: (id: string) => void;
  onReply: () => void;
}) {
  const missing = items.filter((i) => i.label === "missing");
  const byDoc = useMemo(() => {
    const m = new Map<number, Item[]>();
    items.forEach((i) => m.set(docOf(i), [...(m.get(docOf(i)) ?? []), i]));
    return m;
  }, [items]);

  return (
    <div className="flex flex-col gap-5">
      <div>
        <h2 className="mb-3 text-sm font-semibold text-muted-foreground">Client&apos;s message</h2>
        <Highlighted text={request} items={byDoc.get(0) ?? []} activeId={activeId} onHover={onHover} onSelect={onSelect} className="text-[1.12rem] leading-[1.85]" />
      </div>

      {replies.length === 0 && items.every((i) => i.label === "missing") ? (
        <p className="rounded-lg border border-border bg-muted/50 px-3 py-2 text-sm">
          <b className="font-semibold">This message has no project details yet.</b> Send the client the questions, or start a new request with the message where they describe the work.
        </p>
      ) : null}

      {replies.map((r, n) => (
        <div key={n} className="border-l-2 border-border pl-4">
          <h2 className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-muted-foreground">
            <MessageSquareReply className="size-4" /> Client&apos;s reply {n + 1}
          </h2>
          <Highlighted text={r} items={byDoc.get(n + 1) ?? []} activeId={activeId} onHover={onHover} onSelect={onSelect} className="text-[1.05rem] leading-[1.8]" />
        </div>
      ))}

      <button
        type="button"
        onClick={onReply}
        className="flex items-center gap-2 self-start rounded-lg border border-dashed border-border px-3 py-2 text-sm font-medium text-muted-foreground hover:border-foreground/40 hover:text-foreground"
      >
        <MessageSquareReply className="size-4" />
        {replies.length ? "Client replied again? Add their answer" : "Client replied? Add their answer"}
      </button>

      {missing.length > 0 && (
        <div>
          <h3 className="mb-2 text-sm font-semibold text-muted-foreground">Not mentioned at all</h3>
          <div className="flex flex-wrap gap-1.5">
            {missing.map((m) => (
              <button
                key={m.id}
                type="button"
                onClick={() => onSelect(m.id)}
                onMouseEnter={() => onHover(m.id)}
                onMouseLeave={() => onHover(null)}
                className={`gap-slot rounded-md px-2 py-0.5 text-sm font-medium text-gap-ink transition-shadow ${activeId === m.id ? "ring-2 ring-foreground" : ""}`}
              >
                {m.field_label}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="space-y-2 text-sm">
        {meta.injection_flagged ? (
          <p className="flex gap-2 rounded-lg border border-vague-ink/30 bg-vague/40 px-3 py-2 text-vague-ink">
            <ShieldAlert className="mt-0.5 size-4 shrink-0" />
            This message contains text that looks like instructions to an AI. It was treated as plain text and ignored.
          </p>
        ) : null}
        <p className="flex gap-2 text-muted-foreground">
          <ShieldCheck className="mt-0.5 size-4 shrink-0" />
          {meta.pii_masked > 0
            ? `${meta.pii_masked} personal detail${meta.pii_masked > 1 ? "s" : ""} (phone, email, UPI) masked before any AI step.`
            : "Phone numbers, emails and UPI IDs are masked before any AI step."}
        </p>
      </div>
    </div>
  );
}
