"use client";

import { Scale, TriangleAlert } from "lucide-react";
import { motion } from "motion/react";
import type { Conflict, Item } from "@/lib/types";
import type { FindingActions } from "./findings-pane";

function featureName(value: string) {
  const v = value.replace(/^(not needed|later phase):\s*/i, "").trim();
  return v.charAt(0).toUpperCase() + v.slice(1);
}

/** Contradictions in the client's own words, shown before anything else, with one-click choices. */
export function ConflictsPanel({
  conflicts,
  items,
  actions,
  onSelect,
}: {
  conflicts: Conflict[];
  items: Item[];
  actions: FindingActions;
  onSelect: (id: string) => void;
}) {
  if (!conflicts.length) return null;
  const byId = new Map(items.map((i) => [i.id, i]));
  const choose = (it: Item, value: string) => actions.update(it.id, { label: "confirmed", value, source: "user", verified: true });

  return (
    <motion.section
      initial={{ opacity: 0, y: -4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      aria-labelledby="conflicts-title"
      className="mb-7 flex flex-col gap-2"
    >
      <h2 id="conflicts-title" className="text-lg font-bold tracking-tight">
        Check before quoting <span className="ml-1 text-base font-semibold text-muted-foreground tabular-nums">{conflicts.length}</span>
      </h2>
      <p className="mb-1 text-sm text-muted-foreground">Things in the client&apos;s message that don&apos;t add up. A contradiction stays out of the brief until one side is chosen.</p>
      <ul className="flex flex-col gap-2">
        {conflicts.map((c) => {
          const sides = c.item_ids.map((id) => byId.get(id)).filter((x): x is Item => Boolean(x));
          const risk = c.kind === "risk";
          return (
            <li key={c.id} className="relative overflow-hidden rounded-lg border border-vague/60 bg-card py-3 pr-3 pl-4">
              <span aria-hidden className="absolute top-3 bottom-3 left-0 w-1.5 rounded-full bg-vague" />
              <div className="flex items-center gap-1.5 text-xs font-semibold text-vague-ink">
                {risk ? <TriangleAlert className="size-3.5" /> : <Scale className="size-3.5" />}
                {risk ? "Budget vs scope" : `Contradiction · ${c.field_label}`}
              </div>
              {risk ? (
                <p className="mt-1 text-sm">{c.message}</p>
              ) : (
                <>
                  <div className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1">
                    {c.quotes.map((q, i) => (
                      <span key={`${c.id}-${i}`} className="contents">
                        {i > 0 && <span className="text-xs font-semibold text-muted-foreground">but also</span>}
                        <button
                          type="button"
                          onClick={() => sides[i] && onSelect(sides[i].id)}
                          className="client-voice rounded px-0.5 text-left text-[1.02rem] hover:bg-muted"
                          title="Show in the message"
                        >
                          &ldquo;{q}&rdquo;
                        </button>
                      </span>
                    ))}
                  </div>
                  {sides.length >= 2 && (
                    <div className="mt-2 flex flex-wrap items-center gap-1.5">
                      <span className="w-full text-xs text-muted-foreground">If you already know, keep one:</span>
                      {c.field === "features" ? (
                        <>
                          <ChoiceButton onClick={() => choose(sides[0], featureName(sides[0].value))}>Needed: {featureName(sides[0].value).toLowerCase()}</ChoiceButton>
                          <ChoiceButton onClick={() => choose(sides[0], `Not needed: ${featureName(sides[0].value).toLowerCase()}`)}>Not needed</ChoiceButton>
                        </>
                      ) : (
                        sides.map((s) => (
                          <ChoiceButton key={s.id} onClick={() => choose(s, s.value)}>
                            {s.value}
                          </ChoiceButton>
                        ))
                      )}
                    </div>
                  )}
                  <p className="mt-2 text-xs text-muted-foreground">Otherwise it&apos;s the first question to the client.</p>
                </>
              )}
            </li>
          );
        })}
      </ul>
    </motion.section>
  );
}

function ChoiceButton({ onClick, children }: { onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="rounded-full border border-border bg-background px-2.5 py-0.5 text-xs font-medium hover:border-foreground/40 hover:bg-accent"
    >
      {children}
    </button>
  );
}
