"use client";

import { FilePlus2, FolderOpen, HelpCircle, ListChecks, Moon, Sparkles } from "lucide-react";
import { useTheme } from "next-themes";
import { Command, CommandDialog, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from "@/components/ui/command";
import { SAMPLES } from "@/lib/samples";
import { useStore } from "@/lib/store";

export function CommandPalette({
  open,
  onOpenChange,
  onNew,
  onSample,
  onDrafts,
  onAbout,
}: {
  open: boolean;
  onOpenChange: (o: boolean) => void;
  onNew: () => void;
  onSample: (text: string) => void;
  onDrafts: () => void;
  onAbout: () => void;
}) {
  const { resolvedTheme, setTheme } = useTheme();
  const run = (fn: () => void) => () => {
    onOpenChange(false);
    fn();
  };
  return (
    <CommandDialog open={open} onOpenChange={onOpenChange} title="Commands" description="Search for an action">
      <Command>
        <CommandInput placeholder="Type an action or an example…" />
        <CommandList>
          <CommandEmpty>No matching action.</CommandEmpty>
          <CommandGroup heading="Actions">
            <CommandItem onSelect={run(onNew)}><FilePlus2 /> New request</CommandItem>
            <CommandItem onSelect={run(onDrafts)}><FolderOpen /> Open drafts</CommandItem>
            <CommandItem onSelect={run(() => useStore.getState().setUsualOpen(true))}><ListChecks /> My usual questions</CommandItem>
            <CommandItem onSelect={run(() => setTheme(resolvedTheme === "dark" ? "light" : "dark"))}><Moon /> Toggle dark mode</CommandItem>
            <CommandItem onSelect={run(onAbout)}><HelpCircle /> How it works</CommandItem>
          </CommandGroup>
          <CommandGroup heading="Try an example">
            {SAMPLES.map((s) => (
              <CommandItem key={s.id} onSelect={run(() => onSample(s.text))}>
                <Sparkles /> {s.title}
              </CommandItem>
            ))}
          </CommandGroup>
        </CommandList>
      </Command>
    </CommandDialog>
  );
}
