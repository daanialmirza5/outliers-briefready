"use client";

import { Download } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";

type InstallPrompt = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: "accepted" | "dismissed" }> };

/** Shown only when the browser offers to install the app (Chrome, Edge, Android). */
export function InstallButton() {
  const [prompt, setPrompt] = useState<InstallPrompt | null>(null);

  useEffect(() => {
    const onPrompt = (e: Event) => {
      e.preventDefault();
      setPrompt(e as InstallPrompt);
    };
    const onInstalled = () => setPrompt(null);
    window.addEventListener("beforeinstallprompt", onPrompt);
    window.addEventListener("appinstalled", onInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", onPrompt);
      window.removeEventListener("appinstalled", onInstalled);
    };
  }, []);

  if (!prompt) return null;
  return (
    <Button
      variant="ghost"
      size="sm"
      title="Install BriefReady. On Android it then appears when you share a message from WhatsApp."
      onClick={async () => {
        await prompt.prompt();
        const { outcome } = await prompt.userChoice;
        setPrompt(null);
        if (outcome === "accepted")
          toast.success("BriefReady is installed", {
            description: "On Android, long-press a client's message in WhatsApp, tap Share and pick BriefReady.",
          });
      }}
    >
      <Download /> <span className="hidden sm:inline">Install app</span>
    </Button>
  );
}
