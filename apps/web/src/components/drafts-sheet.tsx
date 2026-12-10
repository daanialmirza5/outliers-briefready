"use client";

import { Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { useStore } from "@/lib/store";

function ago(ts: number): string {
  const s = Math.round((Date.now() - ts) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  return new Date(ts).toLocaleDateString();
}

export function DraftsSheet({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const drafts = useStore((s) => s.drafts);
  const current = useStore((s) => s.current);
  const openDraft = useStore((s) => s.openDraft);
  const deleteDraft = useStore((s) => s.deleteDraft);
  const clearAll = useStore((s) => s.clearAll);

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" className="w-full sm:max-w-md">
        <SheetHeader>
          <SheetTitle>Drafts</SheetTitle>
          <SheetDescription>Your last 10 reviews. They are saved in this browser only.</SheetDescription>
        </SheetHeader>
        <div className="flex-1 overflow-y-auto px-4">
          {drafts.length === 0 ? (
            <p className="py-8 text-center text-sm text-muted-foreground">No drafts yet. Review a request and it will appear here.</p>
          ) : (
            <ul className="divide-y divide-border">
              {drafts.map((d) => (
                <li key={d.id} className="flex items-start gap-2 py-3">
                  <button
                    className="min-w-0 flex-1 text-left"
                    onClick={() => {
                      openDraft(d.id);
                      onOpenChange(false);
                    }}
                  >
                    <div className="flex items-center gap-2">
                      <span className="truncate font-semibold">{d.title}</span>
                      {current?.id === d.id && <span className="rounded bg-accent px-1.5 text-xs">Open</span>}
                    </div>
                    <p className="client-voice line-clamp-2 text-sm text-muted-foreground">{d.result.request}</p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {ago(d.at)}, {d.result.counts.readiness}% ready to quote
                    </p>
                  </button>
                  <Button variant="ghost" size="icon-sm" aria-label={`Delete draft ${d.title}`} onClick={() => deleteDraft(d.id)}>
                    <Trash2 />
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </div>
        {drafts.length > 0 && (
          <div className="border-t border-border p-4">
            <Button
              variant="destructive"
              className="w-full"
              onClick={() => {
                if (window.confirm("Delete all drafts and the current review from this browser?")) {
                  clearAll();
                  onOpenChange(false);
                }
              }}
            >
              <Trash2 /> Delete everything
            </Button>
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
}
