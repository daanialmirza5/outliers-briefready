"use client";

import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import type { Agreed, AnalyzeResponse, Change, Question, ScopeCheckResponse, Tone, UIChecklistItem, UIQuestion } from "./types";

export interface Draft {
  id: string;
  at: number;
  title: string;
  result: AnalyzeResponse;
  questions: UIQuestion[];
  checklist: UIChecklistItem[];
  /** HTML of the brief once the user has typed in it; null = generated from the result */
  briefHtml: string | null;
  /** the result changed after the user edited the brief by hand */
  briefStale: boolean;
  /** what the client's latest reply changed; kept across later edits until dismissed */
  replyChanges?: Change[] | null;
  /** the brief as agreed with the client (scope-change guard); later messages are checked against it */
  agreed?: Agreed | null;
  /** every agreed version, oldest first: the evidence trail of how the scope moved */
  agreedHistory?: { version: number; at: number; reason: string }[];
  /** the latest scope check, kept so the user can come back to it */
  scopeCheck?: { at: number; message: string; result: ScopeCheckResponse } | null;
}

/** One of the freelancer's own questions, asked on every brief of a project type ("any" = all types). */
export interface UsualQuestion {
  key: string; // "u-<slug>"
  project_type: string;
  label: string;
  question: string;
  impact: number;
  keywords: string[];
}

export const MAX_USUAL = 15;

interface State {
  input: string;
  tone: Tone;
  current: Draft | null;
  drafts: Draft[];
  usual: UsualQuestion[];
  usualOpen: boolean;
  saveUsual: (q: UsualQuestion) => void;
  removeUsual: (key: string) => void;
  setUsualOpen: (o: boolean) => void;
  markAgreed: (reason: string) => void;
  setScopeCheck: (c: { at: number; message: string; result: ScopeCheckResponse } | null) => void;
  setInput: (s: string) => void;
  setTone: (t: Tone) => void;
  loadResult: (r: AnalyzeResponse) => void;
  applyRecompose: (r: AnalyzeResponse) => void;
  applyReply: (r: AnalyzeResponse) => void;
  dismissChanges: () => void;
  setQuestions: (q: UIQuestion[]) => void;
  setChecklist: (c: UIChecklistItem[]) => void;
  setBriefHtml: (html: string | null) => void;
  openDraft: (id: string) => void;
  deleteDraft: (id: string) => void;
  newRequest: () => void;
  clearAll: () => void;
}

const MAX_DRAFTS = 10;

const toUIQuestion = (q: Question): UIQuestion => ({
  id: q.id,
  field: q.field,
  text: { ...q.text },
  why: q.why,
  quote: q.quote,
  options: q.options ?? [],
  multi: q.multi ?? false,
});

function toChecklist(r: AnalyzeResponse): UIChecklistItem[] {
  return r.checklist.map((c) => ({ ...c, done: false }));
}

function mergeQuestions(old: UIQuestion[], fresh: Question[]): UIQuestion[] {
  const freshIds = new Set(fresh.map((q) => q.id));
  const oldIds = new Set(old.map((q) => q.id));
  const kept = old.filter((q) => q.custom || freshIds.has(q.id));
  return [...kept, ...fresh.filter((q) => !oldIds.has(q.id)).map(toUIQuestion)];
}

function mergeChecklist(old: UIChecklistItem[], r: AnalyzeResponse): UIChecklistItem[] {
  const done = new Map(old.map((c) => [c.text, c.done]));
  const next = r.checklist.map((c) => ({ ...c, done: done.get(c.text) ?? false }));
  return [...next, ...old.filter((c) => c.custom)];
}

const upsert = (drafts: Draft[], d: Draft) => [d, ...drafts.filter((x) => x.id !== d.id)].slice(0, MAX_DRAFTS);

export const useStore = create<State>()(
  persist(
    (set, get) => ({
      input: "",
      tone: "friendly",
      current: null,
      drafts: [],
      usual: [],
      usualOpen: false,
      saveUsual: (q) =>
        set((s) => {
          // saving the same question again updates it instead of asking it twice
          const same = (x: UsualQuestion) => x.project_type === q.project_type && x.question.trim().toLowerCase() === q.question.trim().toLowerCase();
          const others = s.usual.filter((x) => x.key !== q.key && !same(x));
          return { usual: [...others, q].slice(-MAX_USUAL) };
        }),
      removeUsual: (key) => set((s) => ({ usual: s.usual.filter((x) => x.key !== key) })),
      setUsualOpen: (usualOpen) => set({ usualOpen }),
      markAgreed: (reason) => {
        const cur = get().current;
        if (!cur) return;
        const version = (cur.agreed?.version ?? 0) + 1;
        const at = Date.now();
        const agreed: Agreed = {
          version,
          at,
          request: cur.result.request,
          replies: cur.result.replies ?? [],
          projectType: cur.result.meta.project_type,
          items: cur.result.items,
        };
        const d: Draft = { ...cur, agreed, agreedHistory: [...(cur.agreedHistory ?? []), { version, at, reason }], scopeCheck: null };
        set({ current: d, drafts: upsert(get().drafts, d) });
      },
      setScopeCheck: (scopeCheck) => {
        const cur = get().current;
        if (!cur) return;
        const d = { ...cur, scopeCheck };
        set({ current: d, drafts: upsert(get().drafts, d) });
      },
      setInput: (input) => set({ input }),
      setTone: (tone) => set({ tone }),
      loadResult: (r) => {
        const d: Draft = {
          id: crypto.randomUUID(),
          at: Date.now(),
          title: r.brief.title,
          result: r,
          questions: r.questions.map(toUIQuestion),
          checklist: toChecklist(r),
          briefHtml: null,
          briefStale: false,
        };
        set({ current: d, drafts: upsert(get().drafts, d) });
      },
      applyRecompose: (r) => {
        const cur = get().current;
        if (!cur) return;
        const d: Draft = {
          ...cur,
          title: r.brief.title,
          result: r,
          questions: mergeQuestions(cur.questions, r.questions),
          checklist: mergeChecklist(cur.checklist, r),
          briefStale: cur.briefHtml !== null,
        };
        set({ current: d, drafts: upsert(get().drafts, d) });
      },
      applyReply: (r) => {
        const cur = get().current;
        if (!cur) return;
        const d: Draft = {
          ...cur,
          title: r.brief.title,
          result: r,
          // answered questions drop out; the client was sent these, so don't keep stale ones
          questions: mergeQuestions(cur.questions, r.questions),
          checklist: mergeChecklist(cur.checklist, r),
          briefStale: cur.briefHtml !== null,
          replyChanges: r.changes ?? [],
        };
        set({ current: d, drafts: upsert(get().drafts, d) });
      },
      dismissChanges: () => {
        const cur = get().current;
        if (!cur) return;
        const d = { ...cur, replyChanges: null };
        set({ current: d, drafts: upsert(get().drafts, d) });
      },
      setQuestions: (questions) => {
        const cur = get().current;
        if (!cur) return;
        const d = { ...cur, questions };
        set({ current: d, drafts: upsert(get().drafts, d) });
      },
      setChecklist: (checklist) => {
        const cur = get().current;
        if (!cur) return;
        const d = { ...cur, checklist };
        set({ current: d, drafts: upsert(get().drafts, d) });
      },
      setBriefHtml: (briefHtml) => {
        const cur = get().current;
        if (!cur) return;
        const d = { ...cur, briefHtml, briefStale: briefHtml === null ? false : cur.briefStale };
        set({ current: d, drafts: upsert(get().drafts, d) });
      },
      openDraft: (id) => {
        const d = get().drafts.find((x) => x.id === id);
        if (d) set({ current: d, input: d.result.request });
      },
      deleteDraft: (id) =>
        set((s) => ({ drafts: s.drafts.filter((d) => d.id !== id), current: s.current?.id === id ? null : s.current })),
      newRequest: () => set({ current: null, input: "" }),
      clearAll: () => set({ current: null, drafts: [], input: "" }),
    }),
    {
      name: "briefready:v1",
      storage: createJSONStorage(() => localStorage),
      partialize: (s) => ({ input: s.input, tone: s.tone, current: s.current, drafts: s.drafts, usual: s.usual }),
    },
  ),
);
