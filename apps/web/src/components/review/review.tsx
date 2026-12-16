"use client";

import { ChevronDown, Gauge, Loader2, MessageSquareReply, ShieldCheck } from "lucide-react";
import { motion } from "motion/react";
import { useCallback, useMemo, useState } from "react";
import { toast } from "sonner";
import { Readiness } from "@/components/readiness";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { recompose, reply } from "@/lib/api";
import { briefToHtml } from "@/lib/format";
import { STAGES } from "@/lib/labels";
import { type Draft, useStore } from "@/lib/store";
import type { Item } from "@/lib/types";
import { BriefEditor } from "./brief-editor";
import { ChecklistPanel } from "./checklist-panel";
import { ConflictsPanel } from "./conflicts-panel";
import { DecisionMap } from "./decision-map";
import { ExportMenu } from "./export-menu";
import { FindingsPane } from "./findings-pane";
import { QuestionsPanel } from "./questions-panel";
import { ReplyDialog } from "./reply-dialog";
import { RequestPane } from "./request-pane";
import { ScopePanel } from "./scope-panel";
import { WhatChanged } from "./what-changed";

const TYPES: { key: string; label: string }[] = [
  { key: "website", label: "Website" },
  { key: "mobile_app", label: "Mobile app" },
  { key: "branding", label: "Branding & logo" },
  { key: "content", label: "Content & social media" },
  { key: "dashboard", label: "Dashboard & reports" },
  { key: "general", label: "General project" },
];

type Pane = "message" | "findings" | "brief";

export function Review({ draft, onReanalyze }: { draft: Draft; onReanalyze: (text: string, type: string) => void }) {
  const { result, questions, checklist } = draft;
  const tone = useStore((s) => s.tone);
  const setTone = useStore((s) => s.setTone);
  const applyRecompose = useStore((s) => s.applyRecompose);
  const applyReply = useStore((s) => s.applyReply);
  const dismissChanges = useStore((s) => s.dismissChanges);
  const [replyOpen, setReplyOpen] = useState(false);
  const setQuestions = useStore((s) => s.setQuestions);
  const setChecklist = useStore((s) => s.setChecklist);
  const setBriefHtml = useStore((s) => s.setBriefHtml);

  const [activeId, setActiveId] = useState<string | null>(null);
  const [updating, setUpdating] = useState(false);
  const [pane, setPane] = useState<Pane>("findings");
  const [tab, setTab] = useState<string>("brief");
  const [details, setDetails] = useState(false);

  const generatedHtml = useMemo(() => briefToHtml(result, questions, tone), [result, questions, tone]);
  const html = draft.briefHtml ?? generatedHtml;

  const replies = useMemo(() => result.replies ?? [], [result.replies]);

  const pushItems = useCallback(
    async (items: Item[]) => {
      setUpdating(true);
      try {
        applyRecompose(await recompose(result.request, result.meta.project_type, items, replies));
      } catch (e) {
        toast.error(e instanceof Error ? e.message : "Couldn't update the brief.");
      } finally {
        setUpdating(false);
      }
    },
    [applyRecompose, result, replies],
  );

  const sendReply = useCallback(
    async (text: string) => {
      setUpdating(true);
      try {
        const refs = questions.map((q) => ({ field: q.field, quote: q.quote ?? null, text: q.text.friendly }));
        const r = await reply(result.request, result.meta.project_type, result.items, replies, text, refs);
        applyReply(r);
        const ch = r.changes ?? [];
        const settled = ch.filter((c) => c.kind !== "still_open").length;
        if (settled) toast.success(`Brief updated: ${settled} point${settled === 1 ? "" : "s"} settled from the reply.`);
        else toast.message("Reply added, but it didn't settle any open point.");
        setPane("message");
        return true;
      } catch (e) {
        toast.error(e instanceof Error ? e.message : "Couldn't read the reply.");
        return false;
      } finally {
        setUpdating(false);
      }
    },
    [applyReply, questions, replies, result],
  );

  const actions = useMemo(
    () => ({
      onHover: setActiveId,
      update: (id: string, patch: Partial<Item>) => pushItems(result.items.map((i) => (i.id === id ? { ...i, ...patch } : i))),
      remove: (id: string) => pushItems(result.items.filter((i) => i.id !== id)),
    }),
    [pushItems, result.items],
  );

  const select = (id: string) => {
    setActiveId(id);
    setPane("findings");
    requestAnimationFrame(() => document.getElementById(`finding-${id}`)?.scrollIntoView({ behavior: "smooth", block: "center" }));
  };

  const totalMs = result.meta.stages.reduce((a, s) => a + s.ms, 0);
  const c = result.counts;

  return (
    <div className="mx-auto w-full max-w-[1540px] px-3 pb-16 sm:px-5">
      {/* summary header */}
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.2, 0.8, 0.2, 1] }}
        className="glass mt-4 flex flex-wrap items-center justify-between gap-x-6 gap-y-4 rounded-3xl px-5 py-4 sm:px-6"
      >
        <div className="min-w-0">
          <DropdownMenu>
            <DropdownMenuTrigger render={<button className="mb-1 inline-flex items-center gap-1 rounded text-sm text-muted-foreground hover:text-foreground" />}>
              Detected: <span className="font-semibold text-foreground">{result.meta.project_type_label}</span>
              <ChevronDown className="size-3.5" />
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start" className="w-56">
              {TYPES.map((t) => (
                <DropdownMenuItem key={t.key} disabled={t.key === result.meta.project_type} onClick={() => onReanalyze(result.request, t.key)}>
                  Review as {t.label.toLowerCase()}
                </DropdownMenuItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>
          <h1 className="truncate text-2xl font-bold tracking-tight sm:text-[1.75rem]">
            {result.brief.title}
            {draft.agreed ? (
              <button
                type="button"
                onClick={() => setTab("scope")}
                className="ml-2 inline-flex translate-y-[-3px] items-center gap-1 rounded-full border border-ok-ink/40 px-2 py-0.5 align-middle text-xs font-semibold text-ok-ink"
              >
                <ShieldCheck className="size-3.5" /> Agreed v{draft.agreed.version}
              </button>
            ) : null}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground" aria-live="polite">
            <span className="font-semibold text-ok-ink">{c.confirmed} confirmed</span>,{" "}
            <span className="font-semibold text-vague-ink">{c.unclear} unclear</span>,{" "}
            <span className="font-semibold text-gap-ink">{c.missing} missing</span>
            {updating ? (
              <span className="ml-2 inline-flex items-center gap-1"><Loader2 className="size-3.5 animate-spin" /> Updating</span>
            ) : null}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <Readiness value={c.readiness} />
          <Button variant="outline" size="sm" onClick={() => setReplyOpen(true)}>
            <MessageSquareReply /> Client replied
          </Button>
          <Button variant="ghost" size="sm" onClick={() => setDetails(true)}>
            <Gauge /> How this was made
          </Button>
          <ExportMenu html={html} title={result.brief.title} questions={questions} checklist={checklist} tone={tone} />
        </div>
      </motion.div>

      {result.meta.warnings.filter((w) => !w.startsWith("The request contains")).map((w) => (
        <p key={w} className="glass mt-3 rounded-2xl px-4 py-2.5 text-sm text-muted-foreground">{w}</p>
      ))}

      {draft.replyChanges && replies.length > 0 ? (
        <WhatChanged changes={draft.replyChanges} replyNumber={replies.length} onDismiss={dismissChanges} />
      ) : null}

      {/* mobile pane switcher */}
      <div role="tablist" aria-label="Sections" className="glass-strong sticky top-[4.75rem] z-20 mt-3 flex gap-1 rounded-2xl p-1 lg:hidden">
        {([
          ["message", "Message"],
          ["findings", `Findings`],
          ["brief", "Brief"],
        ] as [Pane, string][]).map(([k, label]) => (
          <button
            key={k}
            role="tab"
            aria-selected={pane === k}
            onClick={() => setPane(k)}
            className={`flex-1 rounded-xl px-2 py-2 text-sm font-medium transition-colors ${pane === k ? "bg-primary text-primary-foreground shadow-[inset_0_1px_0_rgb(255_255_255/0.3)]" : "text-muted-foreground"}`}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[minmax(0,0.95fr)_minmax(0,1.05fr)_minmax(0,1.25fr)] lg:gap-6">
        <div className={`${pane === "message" ? "block" : "hidden"} lg:block`}>
          <div className="glass rounded-3xl p-5 sm:p-6 lg:sticky lg:top-24 lg:max-h-[calc(100dvh-7.5rem)] lg:overflow-y-auto">
            <RequestPane
              request={result.request}
              replies={replies}
              items={result.items}
              meta={result.meta}
              activeId={activeId}
              onHover={setActiveId}
              onSelect={select}
              onReply={() => setReplyOpen(true)}
            />
          </div>
        </div>
        <div className={`${pane === "findings" ? "block" : "hidden"} lg:block`}>
          <ConflictsPanel conflicts={result.conflicts ?? []} items={result.items} actions={actions} onSelect={select} />
          <FindingsPane items={result.items} activeId={activeId} actions={actions} />
        </div>
        <div className={`${pane === "brief" ? "block" : "hidden"} lg:block`}>
          <Tabs value={tab} onValueChange={(v) => setTab(String(v))}>
            <TabsList className="w-full">
              <TabsTrigger value="brief">Brief</TabsTrigger>
              <TabsTrigger value="checklist">Checklist <span className="ml-1 text-muted-foreground tabular-nums">{checklist.length}</span></TabsTrigger>
              <TabsTrigger value="questions">Questions <span className="ml-1 text-muted-foreground tabular-nums">{questions.length}</span></TabsTrigger>
              <TabsTrigger value="map">Map</TabsTrigger>
              <TabsTrigger value="scope">Scope</TabsTrigger>
            </TabsList>
            <TabsContent value="brief" keepMounted className="mt-3">
              <BriefEditor
                html={html}
                edited={draft.briefHtml !== null}
                stale={draft.briefStale}
                onChange={(h) => setBriefHtml(h)}
                onReset={() => setBriefHtml(null)}
              />
            </TabsContent>
            <TabsContent value="checklist" className="mt-3">
              <ChecklistPanel items={checklist} onChange={setChecklist} />
            </TabsContent>
            <TabsContent value="questions" className="mt-3">
              <QuestionsPanel title={result.brief.title} questions={questions} tone={tone} onTone={setTone} onChange={setQuestions} />
            </TabsContent>
            <TabsContent value="map" className="mt-3">
              <DecisionMap projectType={result.meta.project_type} items={result.items} questions={questions} tone={tone} />
            </TabsContent>
            <TabsContent value="scope" className="mt-3">
              <ScopePanel draft={draft} onAccept={sendReply} />
            </TabsContent>
          </Tabs>
        </div>
      </div>

      {/* print-only copy of the brief */}
      <div className="print-area hidden" dangerouslySetInnerHTML={{ __html: `<div class="brief-doc">${html}</div>` }} />

      <ReplyDialog
        open={replyOpen}
        onOpenChange={setReplyOpen}
        questions={questions}
        tone={tone}
        replyNumber={replies.length + 1}
        onSubmit={sendReply}
      />

      <Dialog open={details} onOpenChange={setDetails}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>How this brief was made</DialogTitle>
            <DialogDescription>Every step ran on the server in {Math.round(totalMs)} ms.</DialogDescription>
          </DialogHeader>
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
            <dt className="text-muted-foreground">Extraction</dt>
            <dd>{result.meta.mode === "ai" ? `Rules + AI (${result.meta.ai_provider})` : "Rules only (no AI key configured)"}</dd>
            <dt className="text-muted-foreground">Decision graph</dt>
            <dd>{result.meta.graph_source === "neo4j" ? "Neo4j (live)" : "Bundled copy"}</dd>
            <dt className="text-muted-foreground">Quotes rejected</dt>
            <dd>{result.meta.rejected_quotes} (any AI quote not found in the message is dropped)</dd>
            <dt className="text-muted-foreground">Personal details masked</dt>
            <dd>{result.meta.pii_masked}</dd>
          </dl>
          <ol className="mt-2 space-y-1 text-sm">
            {STAGES.map((s, i) => {
              const ms = result.meta.stages.filter((x) => s.server.includes(x.stage)).reduce((a, x) => a + x.ms, 0);
              return (
                <li key={s.key} className="flex justify-between gap-3 border-b border-border/60 py-1">
                  <span>{i + 1}. {s.label}</span>
                  <span className="tabular-nums text-muted-foreground">{ms.toFixed(1)} ms</span>
                </li>
              );
            })}
          </ol>
        </DialogContent>
      </Dialog>
    </div>
  );
}
