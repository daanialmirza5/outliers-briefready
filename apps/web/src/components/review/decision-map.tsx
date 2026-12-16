"use client";

import { Check, CircleDashed, Loader2, Lock, Waves } from "lucide-react";
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { type DecisionGraph, decisionGraph, type GraphDecision } from "@/lib/api";
import { LABELS } from "@/lib/labels";
import { useStore } from "@/lib/store";
import type { Item, Label, Tone, UIQuestion } from "@/lib/types";
import { cn } from "@/lib/utils";

const ICON = { confirmed: Check, unclear: Waves, missing: CircleDashed } as const;
const MILESTONES = ["Quote", "Design", "Build", "Launch"];
const ROW_TITLES = ["Settle first", "Then", "After that", "Last"];

function statusOf(items: Item[], key: string): Label {
  if (items.some((i) => i.field === key && i.label === "confirmed")) return "confirmed";
  if (items.some((i) => i.field === key && i.label === "unclear")) return "unclear";
  return "missing";
}

/** Depth in the dependency graph: a decision sits one row below everything it depends on. */
function levels(decisions: GraphDecision[]): GraphDecision[][] {
  const inPack = new Map(decisions.map((d) => [d.key, d]));
  const depth = new Map<string, number>();
  const visit = (d: GraphDecision, seen: Set<string>): number => {
    const known = depth.get(d.key);
    if (known !== undefined) return known;
    if (seen.has(d.key)) return 0; // a cycle would be a data bug; don't loop on it
    seen.add(d.key);
    const deps = d.depends_on.map((k) => inPack.get(k)).filter((x): x is GraphDecision => !!x);
    const v = deps.length ? 1 + Math.max(...deps.map((x) => visit(x, seen))) : 0;
    depth.set(d.key, v);
    return v;
  };
  decisions.forEach((d) => visit(d, new Set()));
  const rows: GraphDecision[][] = [];
  for (const d of decisions) (rows[depth.get(d.key) ?? 0] ??= []).push(d);
  return rows.filter(Boolean).map((r) => [...r].sort((a, b) => b.impact - a.impact));
}

interface Edge {
  from: string;
  to: string;
  d: string;
}

export function DecisionMap({ projectType, items, questions, tone }: { projectType: string; items: Item[]; questions: UIQuestion[]; tone: Tone }) {
  const [graph, setGraph] = useState<DecisionGraph | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [hover, setHover] = useState<string | null>(null);
  const [edges, setEdges] = useState<Edge[]>([]);
  const box = useRef<HTMLDivElement>(null);
  const nodes = useRef(new Map<string, HTMLButtonElement>());

  const usual = useStore((s) => s.usual);

  useEffect(() => {
    let live = true;
    setGraph(null);
    setError(null);
    decisionGraph(projectType)
      .then((g) => {
        if (!live) return;
        // the freelancer's usual questions for this type join the map, marked as theirs
        const mine = usual
          .filter((u) => u.project_type === projectType || u.project_type === "any")
          .map((u) => ({ key: u.key, label: `${u.label} (yours)`, why: "One of your usual questions.", impact: u.impact, depends_on: [], blocks: ["Quote"], deliverable: null }));
        setGraph({ ...g, decisions: [...g.decisions, ...mine] });
      })
      .catch((e: unknown) => live && setError(e instanceof Error ? e.message : "Couldn't load the decision map."));
    return () => {
      live = false;
    };
  }, [projectType, usual]);

  const rows = useMemo(() => (graph ? levels(graph.decisions) : []), [graph]);
  const status = useMemo(() => new Map((graph?.decisions ?? []).map((d) => [d.key, statusOf(items, d.key)])), [graph, items]);
  const byKey = useMemo(() => new Map((graph?.decisions ?? []).map((d) => [d.key, d])), [graph]);

  const measure = useCallback(() => {
    const root = box.current;
    if (!root || !graph) return;
    const o = root.getBoundingClientRect();
    const out: Edge[] = [];
    for (const d of graph.decisions) {
      const to = nodes.current.get(d.key);
      for (const dep of d.depends_on) {
        const from = nodes.current.get(dep);
        if (!from || !to) continue;
        const a = from.getBoundingClientRect();
        const b = to.getBoundingClientRect();
        const x1 = a.left + a.width / 2 - o.left;
        const y1 = a.bottom - o.top;
        const x2 = b.left + b.width / 2 - o.left;
        const y2 = b.top - o.top;
        const my = (y1 + y2) / 2;
        out.push({ from: dep, to: d.key, d: `M${x1},${y1} C${x1},${my} ${x2},${my} ${x2},${y2 - 3}` });
      }
    }
    setEdges(out);
  }, [graph]);

  useLayoutEffect(() => {
    measure();
    const root = box.current;
    if (!root) return;
    const ro = new ResizeObserver(measure);
    ro.observe(root);
    return () => ro.disconnect();
  }, [measure, rows]);

  if (error) return <p className="rounded-lg bg-muted px-3 py-2 text-sm text-muted-foreground">{error}</p>;
  if (!graph) {
    return (
      <p className="flex items-center gap-2 py-6 text-sm text-muted-foreground">
        <Loader2 className="size-4 animate-spin" /> Loading the decision map
      </p>
    );
  }

  const focus = hover ?? selected;
  const linked = (e: Edge) => focus !== null && (e.from === focus || e.to === focus);
  const sel = selected ? byKey.get(selected) : null;
  const neededBy = sel ? graph.decisions.filter((d) => d.depends_on.includes(sel.key)) : [];
  const question = sel ? questions.find((q) => q.field === sel.key) : null;
  const open = (key: string) => status.get(key) !== "confirmed";

  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        The {graph.decisions.length} decisions a {graph.label.toLowerCase()} needs, in the order they unlock each other. Lines show what
        depends on what. Pick one to see why it matters.
      </p>

      <div ref={box} className="glass-strong relative rounded-2xl p-3 sm:p-4">
        <svg className="pointer-events-none absolute inset-0 size-full overflow-visible" aria-hidden="true">
          {edges.map((e) => (
            <path
              key={`${e.from}-${e.to}`}
              d={e.d}
              fill="none"
              className={cn(
                "transition-[stroke,opacity]",
                linked(e) ? "stroke-foreground opacity-90" : focus ? "stroke-muted-foreground opacity-10" : "stroke-muted-foreground opacity-30",
              )}
              strokeWidth={linked(e) ? 1.75 : 1.25}
              markerEnd="url(#dm-arrow)"
            />
          ))}
          <defs>
            <marker id="dm-arrow" viewBox="0 0 6 6" refX="3" refY="3" markerWidth="6" markerHeight="6" orient="auto">
              <path d="M0,0 L6,3 L0,6 z" className="fill-muted-foreground" />
            </marker>
          </defs>
        </svg>

        <div className="relative space-y-5">
          {rows.map((row, r) => (
            <div key={r}>
              <p className="mb-1.5 text-xs font-medium text-muted-foreground">{ROW_TITLES[Math.min(r, ROW_TITLES.length - 1)]}</p>
              <ul className="flex flex-wrap gap-2">
                {row.map((d) => {
                  const s = status.get(d.key) ?? "missing";
                  const Icon = ICON[s];
                  return (
                    <li key={d.key}>
                      <button
                        ref={(el) => {
                          if (el) nodes.current.set(d.key, el);
                          else nodes.current.delete(d.key);
                        }}
                        type="button"
                        aria-pressed={selected === d.key}
                        aria-label={`${d.label}: ${LABELS[s].name}`}
                        onClick={() => setSelected((k) => (k === d.key ? null : d.key))}
                        onMouseEnter={() => setHover(d.key)}
                        onMouseLeave={() => setHover(null)}
                        onFocus={() => setHover(d.key)}
                        onBlur={() => setHover(null)}
                        className={cn(
                          "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-sm font-medium outline-none transition-shadow",
                          "focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-card",
                          s === "missing" ? "border-dashed border-gap-ink/60 bg-card" : "border-transparent",
                          s === "confirmed" && "bg-ok",
                          s === "unclear" && "bg-vague",
                          selected === d.key && "shadow-[0_0_0_2px_var(--color-foreground)]",
                        )}
                      >
                        <Icon className={cn("size-3.5", LABELS[s].ink)} aria-hidden="true" />
                        {d.label}
                      </button>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </div>
      </div>

      {sel ? (
        <div className="glass rounded-2xl p-4 text-sm" aria-live="polite">
          <p className="font-semibold">
            {sel.label} <span className={cn("ml-1 font-medium", LABELS[status.get(sel.key) ?? "missing"].ink)}>{LABELS[status.get(sel.key) ?? "missing"].name}</span>
          </p>
          <p className="mt-1 text-muted-foreground">{sel.why}</p>
          <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
            {sel.depends_on.length ? (
              <>
                <dt className="text-muted-foreground">Depends on</dt>
                <dd>{sel.depends_on.map((k) => byKey.get(k)?.label ?? k).join(", ")}</dd>
              </>
            ) : null}
            {neededBy.length ? (
              <>
                <dt className="text-muted-foreground">Needed before</dt>
                <dd>{neededBy.map((d) => d.label).join(", ")}</dd>
              </>
            ) : null}
            {sel.blocks.length ? (
              <>
                <dt className="text-muted-foreground">Holds up</dt>
                <dd>{sel.blocks.join(", ")}</dd>
              </>
            ) : null}
          </dl>
          {question && open(sel.key) ? (
            <p className="mt-3 rounded-lg bg-muted px-3 py-2">
              <span className="font-medium">Question for the client: </span>
              {question.text[tone]}
            </p>
          ) : null}
        </div>
      ) : null}

      <div>
        <p className="mb-2 text-sm font-semibold">What you can start</p>
        <ol className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {MILESTONES.map((m) => {
            const waiting = graph.decisions.filter((d) => d.blocks.includes(m) && open(d.key));
            const ready = waiting.length === 0;
            return (
              <li key={m} className={cn("rounded-lg border p-2.5 text-sm", ready ? "border-ok-ink/40 bg-ok/40" : "border-border bg-card")}>
                <p className="flex items-center gap-1.5 font-medium">
                  {ready ? <Check className="size-3.5 text-ok-ink" aria-hidden="true" /> : <Lock className="size-3.5 text-muted-foreground" aria-hidden="true" />}
                  {m}
                </p>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  {ready
                    ? "Nothing open blocks this."
                    : `Waiting on ${waiting.slice(0, 3).map((d) => d.label.toLowerCase()).join(", ")}${waiting.length > 3 ? ` and ${waiting.length - 3} more` : ""}`}
                </p>
              </li>
            );
          })}
        </ol>
      </div>
    </div>
  );
}
