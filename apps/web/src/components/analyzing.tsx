"use client";

import { Check } from "lucide-react";
import { motion } from "motion/react";
import { useEffect, useState } from "react";
import { STAGES } from "@/lib/labels";

/** The pipeline tracker shown while the brief engine works. */
export function Analyzing({ text }: { text: string }) {
  const [step, setStep] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setStep((s) => Math.min(s + 1, STAGES.length - 1)), 170);
    return () => clearInterval(t);
  }, []);

  return (
    <section className="mx-auto grid w-full max-w-4xl gap-10 px-5 pt-14 pb-16 md:grid-cols-[1.2fr_1fr]" aria-live="polite" aria-busy="true">
      <div>
        <h2 className="text-2xl font-bold tracking-tight">Reading the request…</h2>
        <blockquote className="client-voice mt-4 line-clamp-[9] border-l-4 border-border pl-4 text-lg leading-relaxed text-muted-foreground">
          {text}
        </blockquote>
      </div>
      <ol className="space-y-2.5">
        {STAGES.map((s, i) => {
          const done = i < step;
          const active = i === step;
          return (
            <motion.li
              key={s.key}
              initial={{ opacity: 0, x: 8 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.04 }}
              className={`flex items-center gap-3 rounded-lg px-3 py-2 ${active ? "bg-card shadow-sm" : ""}`}
            >
              <span
                className={`grid size-6 place-items-center rounded-full border text-xs font-bold ${
                  done ? "border-transparent bg-ok text-ok-ink" : active ? "border-foreground" : "border-border text-muted-foreground"
                }`}
              >
                {done ? <Check className="size-3.5" /> : i + 1}
              </span>
              <span className={done || active ? "font-medium" : "text-muted-foreground"}>{s.label}</span>
            </motion.li>
          );
        })}
      </ol>
    </section>
  );
}
