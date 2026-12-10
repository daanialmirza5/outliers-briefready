"use client";

import { Loader2 } from "lucide-react";
import { useState } from "react";
import { MicButton } from "@/components/mic-button";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import type { Tone, UIQuestion } from "@/lib/types";

const MAX = 8000;

/** Paste what the client wrote back. Numbered answers are matched to the questions in the order they were sent. */
export function ReplyDialog({
  open,
  onOpenChange,
  questions,
  tone,
  replyNumber,
  onSubmit,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  questions: UIQuestion[];
  tone: Tone;
  replyNumber: number;
  onSubmit: (text: string) => Promise<boolean>;
}) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const t = text.trim();
  const tooLong = text.length > MAX;

  const submit = async () => {
    if (!t || busy || tooLong) return;
    setBusy(true);
    const ok = await onSubmit(t);
    setBusy(false);
    if (ok) {
      setText("");
      onOpenChange(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={(v) => !busy && onOpenChange(v)}>
      <DialogContent className="sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>Client replied? Add reply {replyNumber}</DialogTitle>
          <DialogDescription>
            Paste their answer as it is. Numbered answers like &ldquo;1. …&rdquo; are matched to your questions in the order
            you sent them. Anything they state clearly is added to the brief, with their words quoted.
          </DialogDescription>
        </DialogHeader>

        {questions.length > 0 && (
          <details className="rounded-lg border border-border bg-muted/40 px-3 py-2 text-sm">
            <summary className="cursor-pointer font-medium text-muted-foreground">The {questions.length} questions you sent</summary>
            <ol className="mt-2 list-decimal space-y-1 pl-5">
              {questions.map((q) => (
                <li key={q.id}>{q.text[tone] || q.text.friendly}</li>
              ))}
            </ol>
          </details>
        )}

        <label htmlFor="client-reply" className="sr-only">
          Client&apos;s reply
        </label>
        <textarea
          id="client-reply"
          autoFocus
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
              e.preventDefault();
              submit();
            }
          }}
          rows={7}
          maxLength={MAX + 500}
          placeholder={'e.g. "1. By 20 March  2. Around 40k  3. Yes, online orders please"'}
          className="client-voice block w-full resize-y rounded-lg border border-input bg-card px-3 py-2.5 text-[1.02rem] leading-relaxed outline-none focus:border-ring focus:ring-3 focus:ring-ring/20"
          aria-describedby="reply-hint"
        />
        <DialogFooter className="items-center gap-3 sm:justify-between">
          <span id="reply-hint" className={`text-xs tabular-nums ${tooLong ? "font-semibold text-destructive" : "text-muted-foreground"}`}>
            {tooLong ? `${text.length.toLocaleString()} / ${MAX.toLocaleString()}: please shorten it` : "Ctrl + Enter to update the brief"}
          </span>
          <div className="flex flex-wrap items-center gap-2">
            <MicButton onText={(s) => setText((cur) => (cur ? `${cur.replace(/\s+$/, "")} ${s}` : s))} />
            <Button onClick={submit} disabled={!t || busy || tooLong}>
              {busy ? <Loader2 className="animate-spin" /> : null}
              {busy ? "Reading the reply…" : "Update the brief"}
            </Button>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
