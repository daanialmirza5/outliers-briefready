"use client";

import { Check, CircleDashed, MessageSquareReply, MoreHorizontal, Pencil, Plus, Sparkles, Trash2, User, Waves } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { LABELS } from "@/lib/labels";
import type { Item, Label } from "@/lib/types";

export interface FindingActions {
  onHover: (id: string | null) => void;
  update: (id: string, patch: Partial<Item>) => void;
  remove: (id: string) => void;
}

const HEDGE = ["Must-have at launch", "Nice to have later", "Not needed"];

/** A "could mean" choice as the value it stands for: for hedged items the choice qualifies the thing itself. */
export function choiceValue(item: Item, opt: string): string {
  if (item.could_mean.length !== HEDGE.length || !HEDGE.every((h, i) => item.could_mean[i] === h)) return opt;
  const base = item.value.replace(/^(not needed|later phase):\s*/i, "").trim();
  const name = base.charAt(0).toUpperCase() + base.slice(1);
  if (opt === HEDGE[0]) return name;
  return `${opt === HEDGE[1] ? "Later phase" : "Not needed"}: ${name}`;
}

const ICON: Record<Label, React.ComponentType<{ className?: string }>> = {
  confirmed: Check,
  unclear: Waves,
  missing: CircleDashed,
};

function InlineEdit({ initial, placeholder, onSave, onCancel }: { initial: string; placeholder: string; onSave: (v: string) => void; onCancel: () => void }) {
  const [v, setV] = useState(initial);
  return (
    <form
      className="mt-2 flex gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (v.trim()) onSave(v.trim());
      }}
    >
      <input
        autoFocus
        value={v}
        onChange={(e) => setV(e.target.value)}
        onKeyDown={(e) => e.key === "Escape" && onCancel()}
        placeholder={placeholder}
        maxLength={160}
        className="h-8 min-w-0 flex-1 rounded-md border border-input bg-background px-2.5 text-sm outline-none focus:border-ring focus:ring-2 focus:ring-ring/20"
      />
      <Button type="submit" size="sm" disabled={!v.trim()}>Save</Button>
      <Button type="button" size="sm" variant="ghost" onClick={onCancel}>Cancel</Button>
    </form>
  );
}

function SourceBadge({ item }: { item: Item }) {
  const doc = item.quote?.doc ?? 0;
  if (doc > 0 && item.source !== "user")
    return (
      <Tooltip>
        <TooltipTrigger render={<span className="inline-flex items-center gap-1 rounded bg-muted px-1.5 py-0.5 text-[0.7rem] font-medium text-muted-foreground" />}>
          <MessageSquareReply className="size-3" />
          Reply {doc}
        </TooltipTrigger>
        <TooltipContent>From the client&apos;s reply {doc}. The quote is their exact words.</TooltipContent>
      </Tooltip>
    );
  if (item.source === "rules") return null;
  const user = item.source === "user";
  return (
    <Tooltip>
      <TooltipTrigger render={<span className="inline-flex items-center gap-1 rounded bg-muted px-1.5 py-0.5 text-[0.7rem] font-medium text-muted-foreground" />}>
        {user ? <User className="size-3" /> : <Sparkles className="size-3" />}
        {user ? "You" : "AI"}
      </TooltipTrigger>
      <TooltipContent>{user ? "You set this value." : "Found by AI. Its quote was checked against the message."}</TooltipContent>
    </Tooltip>
  );
}

function ItemRow({ item, active, actions }: { item: Item; active: boolean; actions: FindingActions }) {
  const [editing, setEditing] = useState(false);
  const L = LABELS[item.label];
  const Icon = ICON[item.label];
  const isMissing = item.label === "missing";

  return (
    <motion.li
      layout
      id={`finding-${item.id}`}
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, height: 0, paddingTop: 0, paddingBottom: 0, marginTop: -8 }}
      transition={{ duration: 0.2 }}
      onMouseEnter={() => actions.onHover(item.id)}
      onMouseLeave={() => actions.onHover(null)}
      onFocus={() => actions.onHover(item.id)}
      className={`group relative scroll-mt-28 overflow-hidden rounded-xl transition-shadow ${
        isMissing ? "gap-card py-2.5 pr-2.5 pl-3.5" : "py-3 pr-2 pl-4"
      } ${
        isMissing ? "" : "bg-card shadow-[inset_0_1px_0_var(--glass-edge),0_0_0_1px_var(--glass-rim),0_8px_20px_-14px_rgb(31_41_82/0.35)]"
      } ${active ? "ring-2 ring-primary" : ""}`}
    >
      {!isMissing && <span aria-hidden className={`absolute top-3 bottom-3 left-0 w-1.5 rounded-full ${L.bg}`} />}
      <div className="flex items-start gap-2">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
            <span className={`inline-flex items-center gap-1 font-semibold ${L.ink}`}>
              <Icon className="size-3.5" />
              <span className="sr-only">{L.name}: </span>
              {item.field_label || item.field}
            </span>
            <SourceBadge item={item} />
            {item.conflict && item.label === "unclear" ? (
              <span className="rounded bg-vague/25 px-1.5 py-0.5 text-[0.7rem] font-semibold text-vague-ink">Contradiction</span>
            ) : null}
          </div>

          {isMissing ? (
            <p className="mt-0.5 text-sm leading-snug text-muted-foreground">{item.reason}</p>
          ) : item.label === "confirmed" ? (
            <>
              <p className="mt-1 font-semibold">{item.value}</p>
              {item.quote && <p className="client-voice mt-0.5 text-[0.95rem] text-muted-foreground">&ldquo;{item.quote.text}&rdquo;</p>}
            </>
          ) : (
            <>
              {item.quote && <p className="client-voice mt-1 text-[1.02rem]">&ldquo;{item.quote.text}&rdquo;</p>}
              <p className="mt-1 text-sm text-muted-foreground">{item.reason}</p>
              {item.could_mean.length > 0 && !editing && (
                <div className="mt-2 flex flex-wrap items-center gap-1.5">
                  <span className="w-full text-xs text-muted-foreground">If you already know, pick one:</span>
                  {item.could_mean.map((opt) => (
                    <button
                      key={opt}
                      type="button"
                      onClick={() => actions.update(item.id, { label: "confirmed", value: choiceValue(item, opt), source: "user", verified: true })}
                      className="rounded-full border border-border bg-card px-2.5 py-0.5 text-xs font-medium transition-colors hover:border-primary/40 hover:bg-accent"
                    >
                      {opt}
                    </button>
                  ))}
                </div>
              )}
            </>
          )}

          {editing ? (
            <InlineEdit
              initial={isMissing || item.label === "unclear" ? "" : item.value}
              placeholder={isMissing ? `Your answer for ${item.field_label.toLowerCase()}` : "Exact value"}
              onCancel={() => setEditing(false)}
              onSave={(v) => {
                setEditing(false);
                actions.update(item.id, { label: "confirmed", value: v, source: "user", verified: true });
              }}
            />
          ) : null}
        </div>

        {isMissing && !editing && (
          <Button variant="outline" size="sm" className="shrink-0 self-center" onClick={() => setEditing(true)}>
            <Plus /> I know this
          </Button>
        )}

        {!isMissing && (
          <DropdownMenu>
            <DropdownMenuTrigger render={<Button variant="ghost" size="icon-sm" aria-label={`Actions for ${item.field_label}`} />}>
              <MoreHorizontal />
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-52">
              <DropdownMenuItem onClick={() => setEditing(true)}>
                <Pencil /> {item.label === "confirmed" ? "Edit value" : "Set exact value"}
              </DropdownMenuItem>
              {item.label === "confirmed" ? (
                <DropdownMenuItem onClick={() => actions.update(item.id, { label: "unclear", reason: item.reason || "You marked this as unclear.", source: item.source })}>
                  <Waves /> Mark as unclear
                </DropdownMenuItem>
              ) : (
                <DropdownMenuItem onClick={() => actions.update(item.id, { label: "confirmed", value: item.value, source: "user", verified: true })}>
                  <Check /> Mark as confirmed
                </DropdownMenuItem>
              )}
              <DropdownMenuSeparator />
              <DropdownMenuItem variant="destructive" onClick={() => actions.remove(item.id)}>
                <Trash2 /> Remove finding
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        )}
      </div>
    </motion.li>
  );
}

export function FindingsPane({ items, activeId, actions }: { items: Item[]; activeId: string | null; actions: FindingActions }) {
  const groups: Label[] = ["confirmed", "unclear", "missing"];
  return (
    <div className="flex flex-col gap-7">
      {groups.map((g) => {
        const list = items.filter((i) => i.label === g);
        const L = LABELS[g];
        return (
          <section key={g} aria-labelledby={`group-${g}`}>
            <div className="mb-2.5 flex items-baseline justify-between gap-3">
              <h2 id={`group-${g}`} className="text-lg font-bold tracking-tight">
                {g === "missing" ? (
                  <span className="gap-slot rounded-md px-1.5 text-gap-ink">{L.plural}</span>
                ) : (
                  <span className={`hl ${L.hl} cursor-default`}>{L.plural}</span>
                )}{" "}
                <span className="ml-1 text-base font-semibold text-muted-foreground tabular-nums">{list.length}</span>
              </h2>
            </div>
            <p className="mb-3 text-sm text-muted-foreground">{L.hint}</p>
            {list.length === 0 ? (
              <p className="rounded-xl border border-dashed border-border bg-card/40 px-4 py-3 text-sm text-muted-foreground">
                {g === "confirmed"
                  ? "Nothing specific yet. The questions will help you get the details."
                  : g === "unclear"
                    ? "No vague wording found."
                    : "Every key decision is covered. Nice brief."}
              </p>
            ) : (
              <ul className="flex flex-col gap-2">
                <AnimatePresence initial={false}>
                  {list.map((it) => (
                    <ItemRow key={it.id} item={it} active={activeId === it.id} actions={actions} />
                  ))}
                </AnimatePresence>
              </ul>
            )}
          </section>
        );
      })}
    </div>
  );
}
