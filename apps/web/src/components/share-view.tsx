"use client";

import Highlight from "@tiptap/extension-highlight";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { Copy, Lock, Printer } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Logo } from "@/components/logo";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { copyText, htmlToText } from "@/lib/format";
import { readShare, type SharedBrief } from "@/lib/share";

/** Read-only view of a brief carried in the URL fragment. Parsed by the editor schema, never injected as raw HTML. */
export function ShareView() {
  const [brief, setBrief] = useState<SharedBrief | null | undefined>(undefined);

  useEffect(() => {
    const read = () => setBrief(readShare(window.location.hash));
    read();
    window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, []);

  const editor = useEditor(
    {
      immediatelyRender: false,
      editable: false,
      extensions: [StarterKit.configure({ heading: { levels: [1, 2, 3] }, link: false }), Highlight],
      content: brief?.html ?? "",
      editorProps: { attributes: { class: "brief-doc px-6 py-7 sm:px-10 text-[0.98rem]", "aria-label": "Project brief" } },
    },
    [brief?.html],
  );

  useEffect(() => {
    if (brief) document.title = `${brief.title} | Project brief`;
  }, [brief]);

  return (
    <div className="min-h-dvh bg-background">
      <header className="border-b border-border">
        <div className="mx-auto flex h-14 max-w-4xl items-center justify-between gap-3 px-4 sm:px-6">
          <Link href="/" className="flex items-center gap-2 font-bold tracking-tight">
            <Logo /> BriefReady
          </Link>
          <ThemeToggle />
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
        {brief === undefined ? (
          <div className="h-96 animate-pulse rounded-xl bg-muted" />
        ) : brief === null ? (
          <div className="mx-auto max-w-lg py-16 text-center">
            <h1 className="text-2xl font-bold tracking-tight">This share link is incomplete</h1>
            <p className="mt-3 text-muted-foreground">
              The brief travels inside the link itself, so a link that was cut short can&apos;t be opened. Ask the sender to copy
              the whole link again.
            </p>
            <Button className="mt-6" render={<Link href="/" />}>Review a client message</Button>
          </div>
        ) : (
          <>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3 print:hidden">
              <p className="flex items-center gap-1.5 text-sm text-muted-foreground">
                <Lock className="size-3.5" />
                Shared brief{brief.at ? `, ${new Date(brief.at).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" })}` : ""}. Read only.
              </p>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={async () => {
                    if (await copyText(htmlToText(brief.html, true))) toast.success("Brief copied as Markdown");
                    else toast.error("Couldn't copy. Select the text and copy it manually.");
                  }}
                >
                  <Copy /> Copy
                </Button>
                <Button variant="outline" size="sm" onClick={() => window.print()}>
                  <Printer /> Print or PDF
                </Button>
              </div>
            </div>
            <article className="print-area overflow-hidden rounded-xl border border-border bg-sheet shadow-[0_18px_40px_-28px_rgba(26,34,51,0.45)]">
              <EditorContent editor={editor} />
            </article>
            <p className="mt-6 text-sm text-muted-foreground print:hidden">
              Made with <Link href="/" className="font-medium text-foreground underline underline-offset-2">BriefReady</Link>. The
              link carries the brief itself; nothing is stored on a server.
            </p>
          </>
        )}
      </main>
    </div>
  );
}
