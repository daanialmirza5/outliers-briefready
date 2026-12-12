"use client";

import { Check, CircleDashed, Waves } from "lucide-react";
import { motion, useMotionValue, useReducedMotion, useSpring, useTransform } from "motion/react";
import { useEffect } from "react";

/**
 * Three frosted glass slips floating in perspective: what BriefReady does, as one object.
 * Each slip holds a line of a client's message marked the way the review marks it.
 * They tilt a little toward the pointer; `focus` lifts one slip forward (used while reading).
 */
const SLIPS = [
  {
    key: "confirmed",
    icon: Check,
    label: "Confirmed",
    field: "Budget",
    ink: "text-ok-ink",
    body: (
      <>
        &ldquo;<span className="hl hl-ok cursor-default">Budget is 40k</span>, that&apos;s fixed.&rdquo;
      </>
    ),
  },
  {
    key: "unclear",
    icon: Waves,
    label: "Unclear",
    field: "Look & feel",
    ink: "text-vague-ink",
    body: (
      <>
        &ldquo;Something <span className="hl hl-vague cursor-default">modern</span>, a bit like Apple.&rdquo;
      </>
    ),
  },
  {
    key: "missing",
    icon: CircleDashed,
    label: "Missing",
    field: "Launch date",
    ink: "text-gap-ink",
    body: <span className="gap-slot inline-block rounded-md px-2 py-0.5 font-sans text-[0.8rem] not-italic text-gap-ink">Never mentioned</span>,
  },
] as const;

// resting pose of each slip in the stack: further back = higher and smaller
const POSE = [
  { x: 52, y: 0, z: -50, r: -2 },
  { x: 0, y: 104, z: 0, r: 1.2 },
  { x: 36, y: 208, z: 50, r: -0.8 },
];

export function GlassSlips({ focus = null, className = "" }: { focus?: number | null; className?: string }) {
  const reduce = useReducedMotion();
  const px = useMotionValue(0);
  const py = useMotionValue(0);
  const sx = useSpring(px, { stiffness: 60, damping: 18 });
  const sy = useSpring(py, { stiffness: 60, damping: 18 });
  const rotateY = useTransform(sx, [-1, 1], [-20, -8]);
  const rotateX = useTransform(sy, [-1, 1], [12, 4]);

  useEffect(() => {
    if (reduce || !window.matchMedia("(pointer: fine)").matches) return;
    const move = (e: PointerEvent) => {
      px.set((e.clientX / window.innerWidth) * 2 - 1);
      py.set((e.clientY / window.innerHeight) * 2 - 1);
    };
    window.addEventListener("pointermove", move, { passive: true });
    return () => window.removeEventListener("pointermove", move);
  }, [px, py, reduce]);

  return (
    <div className={`slips relative h-[300px] w-[350px] select-none ${className}`} aria-hidden="true">
      {/* the stack's soft shadow on the desk */}
      <div className="absolute inset-x-10 -bottom-3 h-8 rounded-[50%] bg-[radial-gradient(closest-side,rgb(31_41_82/0.22),transparent)] blur-md dark:bg-[radial-gradient(closest-side,rgb(0_0_0/0.6),transparent)]" />
      <motion.div className="absolute inset-0" style={{ transformStyle: "preserve-3d", rotateX, rotateY }}>
        {SLIPS.map((s, i) => {
          const p = POSE[i];
          const lifted = focus === i;
          const Icon = s.icon;
          return (
            <motion.div
              key={s.key}
              className="absolute top-0 left-0 w-[292px]"
              style={{ transformStyle: "preserve-3d" }}
              initial={reduce ? false : { opacity: 0, x: p.x, y: p.y + 60, z: p.z - 120, rotateZ: p.r * 3 }}
              animate={{ opacity: 1, x: p.x + (lifted ? -6 : 0), y: p.y - (lifted ? 10 : 0), z: p.z + (lifted ? 60 : 0), rotateZ: p.r }}
              transition={{ type: "spring", stiffness: 90, damping: 16, delay: reduce ? 0 : focus === null ? 0.15 + i * 0.12 : 0 }}
            >
              <div className="slip slip-float rounded-2xl px-4 py-3" style={{ animation: `bob ${7 + i}s ease-in-out ${i * -2.3}s infinite` }}>
                <div className="flex items-center gap-2 text-[0.72rem] font-semibold">
                  <span className={`inline-flex items-center gap-1 ${s.ink}`}>
                    <Icon className="size-3.5" /> {s.label}
                  </span>
                  <span className="text-muted-foreground">{s.field}</span>
                </div>
                <p className="client-voice mt-1.5 text-[1.02rem] leading-snug">{s.body}</p>
              </div>
            </motion.div>
          );
        })}
      </motion.div>
    </div>
  );
}
