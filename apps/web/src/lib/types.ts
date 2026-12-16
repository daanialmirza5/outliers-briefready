export type Label = "confirmed" | "unclear" | "missing";
export type Source = "rules" | "ai" | "user";
export type Tone = "friendly" | "formal" | "hinglish";

export interface Quote {
  text: string;
  start: number;
  end: number;
  /** 0 = the original request, n = the client's n-th reply */
  doc?: number;
}

export type ChangeKind = "answered" | "clarified" | "updated" | "added" | "still_open";

export interface Change {
  field: string;
  field_label: string;
  kind: ChangeKind;
  before: Label | null;
  after: Label;
  value: string;
  quote: string | null;
}

export interface Item {
  id: string;
  field: string;
  field_label: string;
  label: Label;
  value: string;
  quote: Quote | null;
  source: Source;
  reason: string;
  could_mean: string[];
  verified: boolean;
  impact: number;
  /** items that contradict each other share an id; none reaches the brief until one is chosen */
  conflict?: string | null;
}

export interface Conflict {
  id: string;
  kind: "contradiction" | "risk";
  field: string;
  field_label: string;
  message: string;
  quotes: string[];
  item_ids: string[];
}

export interface Question {
  id: string;
  field: string;
  text: Record<Tone, string>;
  why: string;
  score: number;
  based_on: Label;
  quote: string | null;
  /** tap-to-answer choices for the client's answer form */
  options?: string[];
  multi?: boolean;
}

export interface ChecklistItem {
  id: string;
  text: string;
  status: "confirmed" | "needs_confirmation";
  field: string | null;
}

export interface BriefSection {
  key: string;
  title: string;
  lines: string[];
  confirmed: boolean;
}

export interface Brief {
  title: string;
  sections: BriefSection[];
  markdown: string;
}

export interface Meta {
  project_type: string;
  project_type_label: string;
  mode: "ai" | "rules";
  ai_provider: string | null;
  graph_source: "neo4j" | "bundled";
  stages: { stage: string; ms: number }[];
  pii_masked: number;
  injection_flagged: boolean;
  rejected_quotes: number;
  warnings: string[];
}

export interface Counts {
  confirmed: number;
  unclear: number;
  missing: number;
  readiness: number;
}

export interface AnalyzeResponse {
  request: string;
  items: Item[];
  questions: Question[];
  checklist: ChecklistItem[];
  brief: Brief;
  counts: Counts;
  meta: Meta;
  /** the client's replies so far, in order (quote.doc n points at replies[n-1]) */
  replies?: string[];
  /** what the latest reply changed; empty after a plain recompose */
  changes?: Change[];
  /** contradictions in the client's words, and budget-vs-scope risks */
  conflicts?: Conflict[];
}

export interface Sample {
  id: string;
  title: string;
  emoji: string;
  text: string;
}

/** A question as the user sees it: server questions plus their own, in their order. */
export interface UIQuestion {
  id: string;
  field: string | null;
  text: Record<Tone, string>;
  why: string;
  custom?: boolean;
  quote?: string | null;
  options?: string[];
  multi?: boolean;
}

export interface UIChecklistItem extends ChecklistItem {
  done: boolean;
  custom?: boolean;
}

export type ScopeKind = "new_work" | "change" | "removal" | "in_scope" | "unclear_ask";

/** One thing a follow-up message asks for, compared with the agreed brief. */
export interface ScopeFlag {
  kind: ScopeKind;
  field: string;
  field_label: string;
  value: string;
  quote: Quote;
  old_value?: string | null;
  old_quote?: string | null;
  reason: string;
}

export interface ScopeCheckResponse {
  message: string;
  doc: number;
  flags: ScopeFlag[];
  summary: { new_work: number; changes: number; removals: number; in_scope: number; unclear_asks: number };
  draft: Record<Tone, string>;
}

/** The brief as agreed with the client; later messages are checked against it. */
export interface Agreed {
  version: number;
  at: number;
  request: string;
  replies: string[];
  projectType: string;
  items: Item[];
}
