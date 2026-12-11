"use client";

import { Plus, X } from "lucide-react";
import { useState } from "react";
import { AutoTextarea } from "@/components/auto-textarea";
import { Button } from "@/components/ui/button";
import type { UIChecklistItem } from "@/lib/types";

export function ChecklistPanel({ items, onChange }: { items: UIChecklistItem[]; onChange: (c: UIChecklistItem[]) => void }) {
  const [draft, setDraft] = useState("");
  const confirmed = items.filter((c) => c.status === "confirmed").length;

  const patch = (id: string, p: Partial<UIChecklistItem>) => onChange(items.map((c) => (c.id === id ? { ...c, ...p } : c)));

  return (
    <div className="rounded-xl border border-border bg-sheet p-5">
      <p className="mb-4 text-sm text-muted-foreground">
        {confirmed} of {items.length} deliverables are backed by something the client said. The rest need confirming before
        you quote.
      </p>
      <ul className="divide-y divide-border">
        {items.map((c) => (
          <li key={c.id} className="group flex items-start gap-3 py-2.5">
            <input
              id={`chk-${c.id}`}
              type="checkbox"
              checked={c.done}
              onChange={(e) => patch(c.id, { done: e.target.checked })}
              className="mt-1 size-4 shrink-0 accent-[var(--primary)]"
            />
            <div className="min-w-0 flex-1">
              <AutoTextarea
                aria-label="Deliverable"
                value={c.text}
                onChange={(e) => patch(c.id, { text: e.target.value.replace(/\n/g, " ") })}
                onKeyDown={(e) => e.key === "Enter" && e.preventDefault()}
                className={`block w-full resize-none overflow-hidden bg-transparent text-[0.95rem] leading-snug outline-none focus:underline ${c.done ? "text-muted-foreground line-through" : ""}`}
              />
              {c.status === "needs_confirmation" ? (
                <span className="mt-0.5 inline-block rounded bg-vague/60 px-1.5 text-xs font-medium text-vague-ink">Needs confirmation</span>
              ) : (
                <span className="mt-0.5 inline-block rounded bg-ok/70 px-1.5 text-xs font-medium text-ok-ink">{c.custom ? "Added by you" : "From the request"}</span>
              )}
            </div>
            <Button
              variant="ghost"
              size="icon-xs"
              aria-label={`Remove ${c.text}`}
              className="opacity-0 group-hover:opacity-100 focus-visible:opacity-100"
              onClick={() => onChange(items.filter((x) => x.id !== c.id))}
            >
              <X />
            </Button>
          </li>
        ))}
      </ul>
      <form
        className="mt-3 flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (!draft.trim()) return;
          onChange([...items, { id: `custom-${Date.now()}`, text: draft.trim(), status: "confirmed", field: null, done: false, custom: true }]);
          setDraft("");
        }}
      >
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Add a deliverable"
          aria-label="New deliverable"
          className="h-8 min-w-0 flex-1 rounded-md border border-input bg-background px-2.5 text-sm outline-none focus:border-ring focus:ring-2 focus:ring-ring/20"
        />
        <Button type="submit" size="sm" variant="outline" disabled={!draft.trim()}>
          <Plus /> Add
        </Button>
      </form>
    </div>
  );
}
