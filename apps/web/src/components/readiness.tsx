"use client";

import { motion } from "motion/react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

export function Readiness({ value }: { value: number }) {
  const r = 17;
  const c = 2 * Math.PI * r;
  const tone = value >= 70 ? "var(--ok-ink)" : value >= 40 ? "var(--vague-ink)" : "var(--gap-ink)";
  return (
    <Tooltip>
      <TooltipTrigger
        render={<div className="flex items-center gap-2.5 rounded-lg px-1 outline-none" tabIndex={0} />}
        aria-label={`Brief readiness ${value} percent`}
      >
        <svg viewBox="0 0 40 40" className="size-10 -rotate-90" aria-hidden="true">
          <circle cx="20" cy="20" r={r} fill="none" stroke="var(--border)" strokeWidth="4" />
          <motion.circle
            cx="20"
            cy="20"
            r={r}
            fill="none"
            stroke={tone}
            strokeWidth="4"
            strokeLinecap="round"
            strokeDasharray={c}
            initial={{ strokeDashoffset: c }}
            animate={{ strokeDashoffset: c * (1 - value / 100) }}
            transition={{ duration: 0.8, ease: [0.2, 0.8, 0.2, 1] }}
          />
        </svg>
        <div className="leading-tight">
          <div className="text-lg font-semibold tabular-nums">{value}%</div>
          <div className="text-xs text-muted-foreground">ready to quote</div>
        </div>
      </TooltipTrigger>
      <TooltipContent className="max-w-64">
        How many of the key decisions are confirmed, weighted by how much each one affects price and timeline. Unclear
        ones count partly.
      </TooltipContent>
    </Tooltip>
  );
}
