"use client";

import { X } from "lucide-react";
import { motion } from "motion/react";
import type { Change, ChangeKind } from "@/lib/types";

const KIND: Record<ChangeKind, { name: string; cls: string }> = {
  answered: { name: "Answered", cls: "hl-ok" },
  clarified: { name: "Now clear", cls: "hl-ok" },
  updated: { name: "Changed", cls: "hl-ok" },
  added: { name: "Added", cls: "hl-ok" },
  still_open: { name: "Still unclear", cls: "hl-vague" },
};

const ORDER: ChangeKind[] = ["answered", "clarified", "updated", "added", "still_open"];

/** What the client's latest reply changed, so the user can check it before sending the brief. */
export function WhatChanged({ changes, replyNumber, onDismiss }: { changes: Change[]; replyNumber: number; onDismiss: () => void }) {
  const sorted = [...changes].sort((a, b) => ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind));
  const closed = changes.filter((c) => c.kind !== "still_open").length;

  return (
    <motion.section
      initial={{ opacity: 0, y: -6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      aria-labelledby="what-changed"
      className="mt-4 rounded-xl border border-border bg-card px-4 py-3"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 id="what-changed" className="text-sm font-semibold">
            What reply {replyNumber} changed
          </h2>
          <p className="text-sm text-muted-foreground">
            {changes.length === 0
              ? "Nothing in this reply answered an open point. The findings are unchanged; you may need to ask again."
              : `${closed} point${closed === 1 ? "" : "s"} settled${changes.length - closed ? `, ${changes.length - closed} still unclear` : ""}. Each one quotes the client's reply.`}
          </p>
        </div>
        <button type="button" onClick={onDismiss} className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground" aria-label="Hide what changed">
          <X className="size-4" />
        </button>
      </div>
      {sorted.length > 0 && (
        <ul className="mt-3 grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
          {sorted.map((c, i) => (
            <li key={`${c.field}-${i}`} className="rounded-lg bg-muted/50 px-3 py-2 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <span className={`hl ${KIND[c.kind].cls} px-1.5 text-xs font-semibold`}>{KIND[c.kind].name}</span>
                <span className="font-semibold">{c.field_label}</span>
              </div>
              {c.kind !== "still_open" && c.value ? <p className="mt-1 font-medium">{c.value}</p> : null}
              {c.quote ? <p className="client-voice mt-0.5 text-muted-foreground">&ldquo;{c.quote}&rdquo;</p> : null}
            </li>
          ))}
        </ul>
      )}
    </motion.section>
  );
}
