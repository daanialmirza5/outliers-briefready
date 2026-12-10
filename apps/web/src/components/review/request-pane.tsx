"use client";

import { ShieldAlert, ShieldCheck } from "lucide-react";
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

export function RequestPane({
  request,
  items,
  meta,
  activeId,
  onHover,
  onSelect,
}: {
  request: string;
  items: Item[];
  meta: Meta;
  activeId: string | null;
  onHover: (id: string | null) => void;
  onSelect: (id: string) => void;
}) {
  const segs = useMemo(() => segments(request, items), [request, items]);
  const missing = items.filter((i) => i.label === "missing");

  return (
    <div className="flex flex-col gap-5">
      <div>
        <h2 className="mb-3 text-sm font-semibold text-muted-foreground">Client&apos;s message</h2>
        <p className="client-voice text-[1.12rem] leading-[1.85] whitespace-pre-wrap break-words">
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
                aria-label={`${LABELS[s.label].name}: ${request.slice(s.start, s.end)}. Show finding.`}
              >
                {request.slice(s.start, s.end)}
              </mark>
            ) : (
              <span key={s.start}>{request.slice(s.start, s.end)}</span>
            ),
          )}
        </p>
      </div>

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
