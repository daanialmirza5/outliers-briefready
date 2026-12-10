"use client";

import Highlight from "@tiptap/extension-highlight";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { Bold, Heading2, Italic, List, ListOrdered, Redo2, RotateCcw, Undo2 } from "lucide-react";
import { useEffect, useRef } from "react";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

function Tool({ label, onClick, active, children }: { label: string; onClick: () => void; active?: boolean; children: React.ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger
        render={<Button variant="ghost" size="icon-sm" aria-label={label} aria-pressed={active} onClick={onClick} className={active ? "bg-muted" : ""} />}
      >
        {children}
      </TooltipTrigger>
      <TooltipContent>{label}</TooltipContent>
    </Tooltip>
  );
}

export function BriefEditor({
  html,
  edited,
  stale,
  onChange,
  onReset,
}: {
  html: string;
  edited: boolean;
  stale: boolean;
  onChange: (html: string) => void;
  onReset: () => void;
}) {
  const applying = useRef(false);
  const editor = useEditor({
    immediatelyRender: false,
    extensions: [StarterKit.configure({ heading: { levels: [1, 2, 3] } }), Highlight],
    content: html,
    editorProps: {
      attributes: {
        class: "brief-doc min-h-[420px] px-6 py-6 sm:px-8 text-[0.97rem]",
        "aria-label": "Project brief, editable",
      },
    },
    onUpdate: ({ editor }) => {
      if (!applying.current) onChange(editor.getHTML());
    },
  });

  // When the brief is still generated (not hand-edited), follow changes from the findings.
  useEffect(() => {
    if (!editor || edited) return;
    if (editor.getHTML() === html) return;
    applying.current = true;
    editor.commands.setContent(html, { emitUpdate: false });
    applying.current = false;
  }, [editor, html, edited]);

  return (
    <div className="overflow-hidden rounded-xl border border-border bg-sheet shadow-[0_18px_40px_-28px_rgba(26,34,51,0.45)]">
      <div className="flex flex-wrap items-center gap-0.5 border-b border-border px-2 py-1.5">
        <Tool label="Bold" active={editor?.isActive("bold")} onClick={() => editor?.chain().focus().toggleBold().run()}><Bold /></Tool>
        <Tool label="Italic" active={editor?.isActive("italic")} onClick={() => editor?.chain().focus().toggleItalic().run()}><Italic /></Tool>
        <Tool label="Section heading" active={editor?.isActive("heading", { level: 2 })} onClick={() => editor?.chain().focus().toggleHeading({ level: 2 }).run()}><Heading2 /></Tool>
        <Tool label="Bullet list" active={editor?.isActive("bulletList")} onClick={() => editor?.chain().focus().toggleBulletList().run()}><List /></Tool>
        <Tool label="Numbered list" active={editor?.isActive("orderedList")} onClick={() => editor?.chain().focus().toggleOrderedList().run()}><ListOrdered /></Tool>
        <span className="mx-1 h-5 w-px bg-border" />
        <Tool label="Undo" onClick={() => editor?.chain().focus().undo().run()}><Undo2 /></Tool>
        <Tool label="Redo" onClick={() => editor?.chain().focus().redo().run()}><Redo2 /></Tool>
        <span className="ml-auto pr-1 text-xs text-muted-foreground">{edited ? "Edited by you" : "Click anywhere to edit"}</span>
        {edited && (
          <Button variant="ghost" size="sm" onClick={onReset}>
            <RotateCcw /> Rebuild
          </Button>
        )}
      </div>
      {stale && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-vague-ink/20 bg-vague/35 px-4 py-2 text-sm text-vague-ink">
          <span>Your findings changed after you edited this brief.</span>
          <Button size="sm" variant="outline" onClick={onReset}>Rebuild from findings</Button>
        </div>
      )}
      <EditorContent editor={editor} />
    </div>
  );
}
