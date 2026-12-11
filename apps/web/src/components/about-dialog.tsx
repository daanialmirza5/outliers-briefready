"use client";

import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";

export function AboutDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-xl">
        <DialogHeader>
          <DialogTitle className="text-xl">How BriefReady reads a request</DialogTitle>
          <DialogDescription>Nothing is assumed. Every finding points back to the client&apos;s own words.</DialogDescription>
        </DialogHeader>
        <div className="space-y-4 text-sm leading-relaxed">
          <dl className="space-y-3">
            <div className="flex gap-3">
              <dt className="w-28 shrink-0"><span className="hl hl-ok font-semibold">Confirmed</span></dt>
              <dd>The client stated it clearly, like a number, a date or a named feature. The exact quote is shown.</dd>
            </div>
            <div className="flex gap-3">
              <dt className="w-28 shrink-0"><span className="hl hl-vague font-semibold">Unclear</span></dt>
              <dd>Mentioned, but open to interpretation: &ldquo;modern&rdquo;, &ldquo;quickly&rdquo;, &ldquo;budget is flexible&rdquo;. You get what it could mean.</dd>
            </div>
            <div className="flex gap-3">
              <dt className="w-28 shrink-0"><span className="rounded px-1.5 py-0.5 font-semibold gap-slot text-gap-ink">Missing</span></dt>
              <dd>A decision this kind of project needs, which the client never mentioned, like budget, pages or launch date.</dd>
            </div>
          </dl>
          <div className="rounded-lg bg-muted p-3">
            <p className="font-semibold">The brief only contains what the client confirmed.</p>
            <p className="text-muted-foreground">
              Everything else says &ldquo;To be confirmed&rdquo; and turns into a question for the client. Quotes are checked
              against the original message, so an invented quote can never appear.
            </p>
          </div>
          <p className="text-muted-foreground">
            Your requests stay in this browser. Phone numbers and emails are masked before any AI step. Use{" "}
            <b>Drafts → Delete everything</b> to clear your history.
          </p>
          <p className="text-muted-foreground">
            On Android, install BriefReady from the browser menu (<b>Add to Home screen</b>). It then shows up when you share a
            message: long-press the client&apos;s message in WhatsApp, tap <b>Share</b> and pick BriefReady.
          </p>
        </div>
      </DialogContent>
    </Dialog>
  );
}
