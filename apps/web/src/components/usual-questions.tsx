"use client";

import { ListPlus, Trash2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { ApiError, recompose } from "@/lib/api";
import { MAX_USUAL, type UsualQuestion, useStore } from "@/lib/store";

const TYPES = [
  { key: "any", label: "Any project" },
  { key: "website", label: "Website" },
  { key: "mobile_app", label: "Mobile app" },
  { key: "branding", label: "Branding & logo" },
  { key: "content", label: "Content & social media" },
  { key: "dashboard", label: "Dashboard & reports" },
];
const IMPORTANCE = [
  { v: 2, label: "Nice to know" },
  { v: 3, label: "Important" },
  { v: 5, label: "Must ask" },
];
const typeLabel = (k: string) => TYPES.find((t) => t.key === k)?.label ?? k;

function makeKey(label: string): string {
  const slug = label
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 28);
  return `u-${slug ? `${slug}-` : ""}${Math.random().toString(36).slice(2, 6)}`;
}

const field = "w-full rounded-lg border border-border bg-background/60 px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-ring";

/** The freelancer's own standing questions, asked on every brief of a project type. Saved in this browser. */
export function UsualQuestionsSheet() {
  const open = useStore((s) => s.usualOpen);
  const setOpen = useStore((s) => s.setUsualOpen);
  const usual = useStore((s) => s.usual);
  const saveUsual = useStore((s) => s.saveUsual);
  const removeUsual = useStore((s) => s.removeUsual);
  const [type, setType] = useState(() => useStore.getState().current?.result.meta.project_type ?? "any");
  const [label, setLabel] = useState("");
  const [question, setQuestion] = useState("");
  const [keywords, setKeywords] = useState("");
  const [impact, setImpact] = useState(3);

  // re-run the open review so the change shows straight away
  async function refresh() {
    const cur = useStore.getState().current;
    if (!cur) return;
    try {
      const r = await recompose(cur.result.request, cur.result.meta.project_type, cur.result.items, cur.result.replies ?? []);
      useStore.getState().applyRecompose(r);
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Couldn't update the open review.");
    }
  }

  async function add(e: React.FormEvent) {
    e.preventDefault();
    if (label.trim().length < 1 || question.trim().length < 3) return;
    const q: UsualQuestion = {
      key: makeKey(label),
      project_type: type,
      label: label.trim().slice(0, 60),
      question: question.trim().slice(0, 240),
      impact,
      keywords: keywords
        .split(",")
        .map((k) => k.trim())
        .filter(Boolean)
        .slice(0, 8),
    };
    saveUsual(q);
    setLabel("");
    setQuestion("");
    setKeywords("");
    toast.success(type === "any" ? "Saved. It will be asked on every brief." : `Saved. It will be asked on every ${typeLabel(type).toLowerCase()} brief.`);
    await refresh();
  }

  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetContent side="right" className="w-full sm:max-w-md">
        <SheetHeader>
          <SheetTitle>My usual questions</SheetTitle>
          <SheetDescription>
            Questions you ask every client of a kind, like a GST invoice or brand fonts. They are ranked with the rest and always asked.
            Saved in this browser only.
          </SheetDescription>
        </SheetHeader>
        <div className="flex-1 overflow-y-auto px-4">
          <form onSubmit={add} className="space-y-3 rounded-xl border border-border p-3">
            <label className="block text-sm font-medium">
              Ask on
              <select className={`${field} mt-1`} value={type} onChange={(e) => setType(e.target.value)}>
                {TYPES.map((t) => (
                  <option key={t.key} value={t.key}>
                    {t.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm font-medium">
              Short name
              <input className={`${field} mt-1`} value={label} onChange={(e) => setLabel(e.target.value)} maxLength={60} placeholder="GST invoice" required />
            </label>
            <label className="block text-sm font-medium">
              The question, as you would ask it
              <textarea
                className={`${field} mt-1 min-h-20`}
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                maxLength={240}
                placeholder="Do you need a GST invoice for this work?"
                required
              />
            </label>
            <label className="block text-sm font-medium">
              Words that mean the client brought it up <span className="font-normal text-muted-foreground">(optional, comma separated)</span>
              <input className={`${field} mt-1`} value={keywords} onChange={(e) => setKeywords(e.target.value)} placeholder="GST, invoice, bill" />
            </label>
            <div role="radiogroup" aria-label="How important" className="flex gap-1">
              {IMPORTANCE.map((o) => (
                <button
                  type="button"
                  key={o.v}
                  role="radio"
                  aria-checked={impact === o.v}
                  onClick={() => setImpact(o.v)}
                  className={`flex-1 rounded-md border px-2 py-1.5 text-xs font-medium ${impact === o.v ? "border-foreground bg-foreground text-background" : "border-border text-muted-foreground hover:text-foreground"}`}
                >
                  {o.label}
                </button>
              ))}
            </div>
            <Button type="submit" className="w-full" disabled={usual.length >= MAX_USUAL}>
              <ListPlus /> {usual.length >= MAX_USUAL ? `Limit of ${MAX_USUAL} reached` : "Save question"}
            </Button>
          </form>

          <h3 className="mt-5 mb-1 text-sm font-semibold">Saved ({usual.length})</h3>
          {usual.length === 0 ? (
            <p className="py-4 text-sm text-muted-foreground">None yet. Add the questions you find yourself asking every client.</p>
          ) : (
            <ul className="divide-y divide-border pb-4">
              {usual.map((q) => (
                <li key={q.key} className="flex items-start gap-2 py-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold">{q.label}</span>
                      <span className="rounded bg-accent px-1.5 text-xs">{typeLabel(q.project_type)}</span>
                    </div>
                    <p className="text-sm text-muted-foreground">{q.question}</p>
                    {q.keywords.length > 0 && <p className="mt-0.5 text-xs text-muted-foreground">Spots: {q.keywords.join(", ")}</p>}
                  </div>
                  <Button
                    variant="ghost"
                    size="icon-sm"
                    aria-label={`Delete usual question ${q.label}`}
                    onClick={async () => {
                      removeUsual(q.key);
                      await refresh();
                    }}
                  >
                    <Trash2 />
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </SheetContent>
    </Sheet>
  );
}
