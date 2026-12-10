"use client";

import { ChevronDown, ClipboardList, Copy, Download, FileText, Link2, MessageCircle, Printer } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { checklistText, copyText, download, htmlToText, questionsMessage, slug } from "@/lib/format";
import { shareUrl } from "@/lib/share";
import type { Tone, UIChecklistItem, UIQuestion } from "@/lib/types";

export function ExportMenu({
  html,
  title,
  questions,
  checklist,
  tone,
}: {
  html: string;
  title: string;
  questions: UIQuestion[];
  checklist: UIChecklistItem[];
  tone: Tone;
}) {
  const copy = async (text: string, done: string) => {
    if (await copyText(text)) toast.success(done);
    else toast.error("Couldn't copy. Select the text and copy it manually.");
  };
  return (
    <div className="flex items-center">
      <Button className="rounded-r-none" onClick={() => copy(htmlToText(html, true), "Brief copied as Markdown")}>
        <Copy /> Copy brief
      </Button>
      <DropdownMenu>
        <DropdownMenuTrigger render={<Button className="rounded-l-none border-l border-primary-foreground/25 px-2" aria-label="More export options" />}>
          <ChevronDown />
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-60">
          <DropdownMenuItem onClick={() => copy(htmlToText(html, false), "Brief copied as plain text")}>
            <FileText /> Copy brief as plain text
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => copy(shareUrl(title, html), "Read-only link copied. The brief travels inside the link.")}>
            <Link2 /> Copy read-only link
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => copy(questionsMessage(questions, tone), "Questions copied. Paste them into WhatsApp.")}>
            <MessageCircle /> Copy questions for WhatsApp
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => copy(checklistText(checklist), "Checklist copied")}>
            <ClipboardList /> Copy checklist
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem
            onClick={() => {
              download(`brief-${slug(title)}.md`, htmlToText(html, true));
              toast.success("Downloaded the brief (.md)");
            }}
          >
            <Download /> Download .md
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => window.print()}>
            <Printer /> Print or save as PDF
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  );
}
