"use client";

import { Check } from "lucide-react";
import { motion } from "motion/react";
import { useEffect, useState } from "react";
import { GlassSlips } from "@/components/glass-slips";
import { STAGES } from "@/lib/labels";

/** The pipeline tracker shown while the brief engine works; the glass slips take turns lifting as it reads. */
export function Analyzing({ text }: { text: string }) {
  const [step, setStep] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setStep((s) => Math.min(s + 1, STAGES.length - 1)), 170);
    return () => clearInterval(t);
  }, []);

  return (
    <section className="mx-auto grid w-full max-w-5xl items-start gap-8 px-5 pt-10 pb-16 md:grid-cols-[minmax(0,1fr)_340px] md:pt-14" aria-live="polite" aria-busy="true">
      <div>
        <h2 className="text-[1.75rem] font-bold tracking-tight">Reading the request…</h2>
        <blockquote className="glass client-voice mt-5 line-clamp-[8] rounded-3xl px-6 py-5 text-lg leading-relaxed text-muted-foreground">
          {text}
        </blockquote>
        <GlassSlips focus={step % 3} className="mx-auto mt-6 origin-top scale-[0.8] md:mt-10 md:scale-90" />
      </div>
      <ol className="glass rounded-3xl p-3">
        {STAGES.map((s, i) => {
          const done = i < step;
          const active = i === step;
          return (
            <motion.li
              key={s.key}
              initial={{ opacity: 0, x: 8 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.04 }}
              className="relative flex items-center gap-3 rounded-xl px-3 py-2.5"
            >
              {active ? (
                <motion.span
                  layoutId="stage-bead"
                  className="absolute inset-0 z-0 rounded-xl bg-card shadow-[inset_0_1px_0_var(--glass-edge),0_0_0_1px_var(--glass-rim),0_6px_16px_-10px_rgb(31_41_82/0.4)]"
                  transition={{ type: "spring", stiffness: 380, damping: 32 }}
                />
              ) : null}
              <span
                className={`relative z-10 grid size-6 place-items-center rounded-full border text-xs font-bold transition-colors ${
                  done ? "border-transparent bg-ok text-ok-ink" : active ? "border-primary text-primary" : "border-border text-muted-foreground"
                }`}
              >
                {done ? <Check className="size-3.5" /> : i + 1}
              </span>
              <span className={`relative z-10 ${done || active ? "font-medium" : "text-muted-foreground"}`}>{s.label}</span>
            </motion.li>
          );
        })}
      </ol>
    </section>
  );
}
