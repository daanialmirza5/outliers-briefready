"use client";

import { Mic, MicOff } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";

/* Minimal typing for the Web Speech API (not in lib.dom for every browser). */
interface SpeechResult { isFinal: boolean; 0: { transcript: string } }
interface SpeechEvent { resultIndex: number; results: ArrayLike<SpeechResult> }
interface Recognition {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  start: () => void;
  stop: () => void;
  onresult: ((e: SpeechEvent) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
}
type RecognitionCtor = new () => Recognition;

const LANGS = [
  { code: "en-IN", label: "English" },
  { code: "hi-IN", label: "हिंदी" },
  { code: "mr-IN", label: "मराठी" },
] as const;

function getCtor(): RecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as { SpeechRecognition?: RecognitionCtor; webkitSpeechRecognition?: RecognitionCtor };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

/**
 * Dictate a client's message or call notes. Speech is turned into text by the browser;
 * the text lands in the box for the user to check before anything is reviewed.
 */
export function MicButton({ onText }: { onText: (text: string) => void }) {
  const [supported, setSupported] = useState(false);
  const [listening, setListening] = useState(false);
  const [lang, setLang] = useState<(typeof LANGS)[number]["code"]>("en-IN");
  const rec = useRef<Recognition | null>(null);

  useEffect(() => setSupported(getCtor() !== null), []);
  useEffect(() => () => rec.current?.stop(), []);

  const toggle = useCallback(() => {
    if (listening) {
      rec.current?.stop();
      return;
    }
    const Ctor = getCtor();
    if (!Ctor) return;
    const r = new Ctor();
    r.lang = lang;
    r.continuous = true;
    r.interimResults = false;
    r.onresult = (e) => {
      let text = "";
      for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) text += e.results[i][0].transcript;
      if (text.trim()) onText(text.trim());
    };
    r.onerror = (e) => {
      if (e.error === "not-allowed" || e.error === "service-not-allowed") toast.error("Microphone access is blocked. Allow it in the browser to dictate.");
      else if (e.error !== "no-speech" && e.error !== "aborted") toast.error("Dictation stopped. Try again, or type instead.");
    };
    r.onend = () => setListening(false);
    rec.current = r;
    try {
      r.start();
      setListening(true);
    } catch {
      setListening(false);
    }
  }, [lang, listening, onText]);

  if (!supported) return null;

  return (
    <div className="flex items-center gap-1">
      <Button
        type="button"
        variant={listening ? "destructive" : "outline"}
        size="sm"
        onClick={toggle}
        aria-pressed={listening}
        aria-label={listening ? "Stop dictation" : `Dictate in ${LANGS.find((l) => l.code === lang)?.label}`}
      >
        {listening ? <MicOff /> : <Mic />}
        {listening ? "Stop" : "Dictate"}
      </Button>
      <div role="radiogroup" aria-label="Dictation language" className="flex rounded-md border border-border p-0.5 text-xs">
        {LANGS.map((l) => (
          <button
            key={l.code}
            type="button"
            role="radio"
            aria-checked={lang === l.code}
            disabled={listening}
            onClick={() => setLang(l.code)}
            className={`rounded px-1.5 py-0.5 ${lang === l.code ? "bg-foreground text-background" : "text-muted-foreground hover:text-foreground"}`}
          >
            {l.label}
          </button>
        ))}
      </div>
      {listening ? <span className="sr-only" aria-live="polite">Listening</span> : null}
    </div>
  );
}
