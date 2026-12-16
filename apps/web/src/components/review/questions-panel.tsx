"use client";

import { DndContext, type DragEndEvent, KeyboardSensor, PointerSensor, closestCenter, useSensor, useSensors } from "@dnd-kit/core";
import { SortableContext, arrayMove, sortableKeyboardCoordinates, useSortable, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { Copy, GripVertical, Info, Link2, ListChecks, Plus, X } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { AutoTextarea } from "@/components/auto-textarea";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { answerUrl } from "@/lib/answer";
import { copyText, questionsMessage } from "@/lib/format";
import { useStore } from "@/lib/store";
import type { Tone, UIQuestion } from "@/lib/types";

const TONES: { key: Tone; label: string }[] = [
  { key: "friendly", label: "Friendly" },
  { key: "formal", label: "Formal" },
  { key: "hinglish", label: "Hinglish" },
];

function Row({ q, n, tone, onEdit, onRemove }: { q: UIQuestion; n: number; tone: Tone; onEdit: (t: string) => void; onRemove: () => void }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id: q.id });
  const text = q.text[tone] || q.text.friendly;
  return (
    <li
      ref={setNodeRef}
      style={{ transform: CSS.Transform.toString(transform), transition }}
      className={`group flex items-start gap-2 rounded-lg bg-card px-2 py-2.5 ${isDragging ? "z-10 shadow-lg ring-1 ring-border" : ""}`}
    >
      <button
        type="button"
        className="mt-1 cursor-grab touch-none rounded p-0.5 text-muted-foreground hover:text-foreground active:cursor-grabbing"
        aria-label={`Reorder question ${n}`}
        {...attributes}
        {...listeners}
      >
        <GripVertical className="size-4" />
      </button>
      <span className="mt-0.5 w-5 shrink-0 text-right font-semibold tabular-nums text-muted-foreground">{n}.</span>
      <AutoTextarea
        aria-label={`Question ${n}`}
        value={text}
        onChange={(e) => onEdit(e.target.value)}
        className="min-w-0 flex-1 resize-none overflow-hidden bg-transparent text-[0.97rem] leading-relaxed outline-none focus:rounded focus:bg-muted/60 focus:px-1"
      />
      <div className="flex shrink-0 items-center opacity-60 transition-opacity group-hover:opacity-100 focus-within:opacity-100">
        {q.why && (
          <Tooltip>
            <TooltipTrigger render={<Button variant="ghost" size="icon-xs" aria-label="Why ask this" />}>
              <Info />
            </TooltipTrigger>
            <TooltipContent className="max-w-60">{q.custom ? "Your own question." : `Why ask: ${q.why}`}</TooltipContent>
          </Tooltip>
        )}
        <Button
          variant="ghost"
          size="icon-xs"
          aria-label={`Copy question ${n}`}
          onClick={async () => (await copyText(text)) && toast.success("Question copied")}
        >
          <Copy />
        </Button>
        <Button variant="ghost" size="icon-xs" aria-label={`Remove question ${n}`} onClick={onRemove}>
          <X />
        </Button>
      </div>
    </li>
  );
}

export function QuestionsPanel({
  title,
  questions,
  tone,
  onTone,
  onChange,
}: {
  title: string;
  questions: UIQuestion[];
  tone: Tone;
  onTone: (t: Tone) => void;
  onChange: (q: UIQuestion[]) => void;
}) {
  const [draft, setDraft] = useState("");
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 4 } }), useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }));

  const onDragEnd = (e: DragEndEvent) => {
    if (!e.over || e.active.id === e.over.id) return;
    const from = questions.findIndex((q) => q.id === e.active.id);
    const to = questions.findIndex((q) => q.id === e.over!.id);
    onChange(arrayMove(questions, from, to));
  };

  return (
    <div className="glass-strong rounded-2xl p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div role="radiogroup" aria-label="Tone" className="inline-flex rounded-lg bg-muted p-0.5">
          {TONES.map((t) => (
            <button
              key={t.key}
              role="radio"
              aria-checked={tone === t.key}
              onClick={() => onTone(t.key)}
              className={`rounded-md px-3 py-1 text-sm font-medium transition-colors ${tone === t.key ? "bg-card shadow-sm" : "text-muted-foreground hover:text-foreground"}`}
            >
              {t.label}
            </button>
          ))}
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="outline" onClick={() => useStore.getState().setUsualOpen(true)}>
            <ListChecks /> My usual questions
          </Button>
          <Button
            size="sm"
            variant="outline"
            disabled={!questions.length}
            onClick={async () => {
              if (await copyText(answerUrl(title, questions, tone)))
                toast.success("Answer link copied", {
                  description: "Send it to the client. They tap their answers and send them back on WhatsApp; paste that into Client replied.",
                });
            }}
          >
            <Link2 /> Answer link
          </Button>
          <Button
            size="sm"
            disabled={!questions.length}
            onClick={async () => (await copyText(questionsMessage(questions, tone))) && toast.success("Questions copied. Paste them into WhatsApp.")}
          >
            <Copy /> Copy for WhatsApp
          </Button>
        </div>
      </div>
      <p className="mb-3 text-sm text-muted-foreground">
        Ordered by how much each answer changes the price and timeline. Drag to reorder, or click a question to reword it.
      </p>
      {questions.length === 0 ? (
        <p className="rounded-lg border border-dashed border-border px-4 py-3 text-sm text-muted-foreground">No open questions. Add your own below.</p>
      ) : (
        <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={onDragEnd}>
          <SortableContext items={questions.map((q) => q.id)} strategy={verticalListSortingStrategy}>
            <ol className="flex flex-col gap-1">
              {questions.map((q, i) => (
                <Row
                  key={q.id}
                  q={q}
                  n={i + 1}
                  tone={tone}
                  onEdit={(t) => onChange(questions.map((x) => (x.id === q.id ? { ...x, text: { ...x.text, [tone]: t } } : x)))}
                  onRemove={() => onChange(questions.filter((x) => x.id !== q.id))}
                />
              ))}
            </ol>
          </SortableContext>
        </DndContext>
      )}
      <form
        className="mt-3 flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          const t = draft.trim();
          if (!t) return;
          onChange([...questions, { id: `custom-${Date.now()}`, field: null, text: { friendly: t, formal: t, hinglish: t }, why: "", custom: true }]);
          setDraft("");
        }}
      >
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Add your own question"
          aria-label="New question"
          className="h-8 min-w-0 flex-1 rounded-md border border-input bg-background px-2.5 text-sm outline-none focus:border-ring focus:ring-2 focus:ring-ring/20"
        />
        <Button type="submit" size="sm" variant="outline" disabled={!draft.trim()}>
          <Plus /> Add
        </Button>
      </form>
    </div>
  );
}
