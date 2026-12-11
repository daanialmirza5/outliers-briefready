# Progress against the Round 1 plan

The plan's feature table (page 8), turned into a checklist. Each row names the commit that delivered it and the test that proves it. Commit links point to `github.com/daanialmirza5/outliers-briefready`.

## The capabilities the problem statement asks for

| | Problem statement asks for | BriefReady feature | Commits | How it is proved |
|---|---|---|---|---|
| ✅ | Accept one pasted request and show its original wording beside the review | Split review screen. The original text is highlighted, and each highlight is linked both ways to its item (hover lights up the quote; click scrolls to the item). | [`3dd62cc`](https://github.com/daanialmirza5/outliers-briefready/commit/3dd62cc), [`004576b`](https://github.com/daanialmirza5/outliers-briefready/commit/004576b) | `e2e/happy.mjs`: "review shows three groups, quotes and original request" |
| ✅ | Extract deliverables, features, constraints, dates, responsibilities | Two engines, rules and AI, run in parallel. Every item has character-level quotes. | [`3ad8668`](https://github.com/daanialmirza5/outliers-briefready/commit/3ad8668), [`5101aff`](https://github.com/daanialmirza5/outliers-briefready/commit/5101aff), [`845bfe0`](https://github.com/daanialmirza5/outliers-briefready/commit/845bfe0) | [EVAL.md](EVAL.md), [EVAL-holdout.md](EVAL-holdout.md) (held-out precision 96%, recall 71%) |
| ✅ | Label Confirmed / Unclear / Missing and cite the phrase | Quote verifier. Missing comes from the decision graph. | [`5670ff3`](https://github.com/daanialmirza5/outliers-briefready/commit/5670ff3), [`5101aff`](https://github.com/daanialmirza5/outliers-briefready/commit/5101aff) | `tests/test_verify.py`. The eval checks every quote character by character: 0 invalid in 156. |
| ✅ | Flag vague terms and find unsettled decisions | Vague-word lexicon (English and Hinglish) with "could mean…" options. Hedges ("maybe", "if possible") become Unclear. | [`3ad8668`](https://github.com/daanialmirza5/outliers-briefready/commit/3ad8668), [`845bfe0`](https://github.com/daanialmirza5/outliers-briefready/commit/845bfe0) | `tests/test_extract.py`. Vague-word recall: 73% held-out. |
| ✅ | An editable brief and checklist from confirmed details only, with "To be confirmed" for the rest | Firewall composer (typed `ConfirmedItem` only), TipTap rich-text editor, deliverables checklist | [`5101aff`](https://github.com/daanialmirza5/outliers-briefready/commit/5101aff), [`004576b`](https://github.com/daanialmirza5/outliers-briefready/commit/004576b) | `tests/test_firewall.py` (Hypothesis property test) |
| ✅ | Short, prioritised questions to copy and send | Ranker keeps the top 7. Three tones. Edit, reorder by drag, add your own, copy one or all as a WhatsApp message. | [`5101aff`](https://github.com/daanialmirza5/outliers-briefready/commit/5101aff), [`004576b`](https://github.com/daanialmirza5/outliers-briefready/commit/004576b) | `e2e/happy.mjs` clipboard checks |
| ✅ | Users can edit and copy the result, with no integrations | Inline editing, undo, browser autosave, the last 10 drafts, copy, `.md` download, print / PDF. No account. | [`004576b`](https://github.com/daanialmirza5/outliers-briefready/commit/004576b), [`ff94529`](https://github.com/daanialmirza5/outliers-briefready/commit/ff94529) | `e2e/happy.mjs`: "draft persists after reload", "copy brief as Markdown" |

## "Also planned (if time allows)"

| | Item | Commits |
|---|---|---|
| ✅ | "Could mean…" hints for vague words | [`3ad8668`](https://github.com/daanialmirza5/outliers-briefready/commit/3ad8668) |
| ✅ | A reason on every Unclear item (a numeric confidence score was not added) | [`5101aff`](https://github.com/daanialmirza5/outliers-briefready/commit/5101aff) |
| ✅ | Graph view of how decisions depend on each other (the **Map** tab) | [`f7f2724`](https://github.com/daanialmirza5/outliers-briefready/commit/f7f2724) |
| ✅ | Export to PDF or a printable one-pager | [`004576b`](https://github.com/daanialmirza5/outliers-briefready/commit/004576b), [`ff94529`](https://github.com/daanialmirza5/outliers-briefready/commit/ff94529) |
| ✅ | Dark mode, keyboard shortcuts (Ctrl+Enter, Ctrl+K), screen-reader labels | [`2062f6c`](https://github.com/daanialmirza5/outliers-briefready/commit/2062f6c), [`3dd62cc`](https://github.com/daanialmirza5/outliers-briefready/commit/3dd62cc), [`ff94529`](https://github.com/daanialmirza5/outliers-briefready/commit/ff94529) |
| ✅ | Sample requests to try in one click | [`2062f6c`](https://github.com/daanialmirza5/outliers-briefready/commit/2062f6c), [`3dd62cc`](https://github.com/daanialmirza5/outliers-briefready/commit/3dd62cc) |

## Added beyond the plan (12 Dec)

| | Item | Commits | How it is proved |
|---|---|---|---|
| ✅ | Conflict detector: contradictions become one pointed question and stay out of the brief | [`44317dd`](https://github.com/daanialmirza5/outliers-briefready/commit/44317dd) | `tests/test_conflicts.py` (including cases that must not be flagged); `e2e/happy.mjs`: "contradictions in the request become the first question" |
| ✅ | Client answer link: tap-to-answer page that sends a numbered WhatsApp reply | [`2168768`](https://github.com/daanialmirza5/outliers-briefready/commit/2168768) | `tests/test_answer_options.py`; `e2e/happy.mjs`: "client answer link" round trip on a phone-sized screen |
| ✅ | Import a WhatsApp chat, email, Word or PDF, read in the browser | [`5f9a069`](https://github.com/daanialmirza5/outliers-briefready/commit/5f9a069) | `e2e/happy.mjs`: "import a WhatsApp chat export and keep only the client" |
| ✅ | Installable app with an Android share target (share a message or exported chat into BriefReady) | [`1ca157b`](https://github.com/daanialmirza5/outliers-briefready/commit/1ca157b) | `e2e/happy.mjs`: "installable app: a chat shared from WhatsApp opens in the box" (no installability errors; multipart share → text in the box; cache emptied) |

## Technology stack (plan page 9)

| | Layer | Commits |
|---|---|---|
| ✅ | Next.js 15, React 19, TypeScript, Tailwind CSS v4, shadcn/ui | [`2062f6c`](https://github.com/daanialmirza5/outliers-briefready/commit/2062f6c) |
| ✅ | TipTap and Zustand (persisted in the browser) | [`004576b`](https://github.com/daanialmirza5/outliers-briefready/commit/004576b) |
| ✅ | FastAPI, Pydantic v2 | [`5670ff3`](https://github.com/daanialmirza5/outliers-briefready/commit/5670ff3) |
| ✅ | LangGraph, with a parallel extract and a verify → retry edge | [`5101aff`](https://github.com/daanialmirza5/outliers-briefready/commit/5101aff) |
| ✅ | dateparser, RapidFuzz, custom lexicon (spaCy replaced, see [CHANGES.md](CHANGES.md)) | [`3ad8668`](https://github.com/daanialmirza5/outliers-briefready/commit/3ad8668) |
| ✅ | AI providers with fallback (LiteLLM replaced by a small client) | [`5101aff`](https://github.com/daanialmirza5/outliers-briefready/commit/5101aff) |
| ✅ | Neo4j, Cypher and a native vector index | [`5bb6582`](https://github.com/daanialmirza5/outliers-briefready/commit/5bb6582) |
| ✅ | Personal-data masking (Presidio replaced by recognisers written in code) | [`5101aff`](https://github.com/daanialmirza5/outliers-briefready/commit/5101aff) |
| ✅ | n8n nightly check (optional) | [`e943469`](https://github.com/daanialmirza5/outliers-briefready/commit/e943469) |
| ✅ | pytest, Hypothesis, browser E2E, promptfoo, Langfuse | [`5101aff`](https://github.com/daanialmirza5/outliers-briefready/commit/5101aff), [`401feed`](https://github.com/daanialmirza5/outliers-briefready/commit/401feed), [`7b09b55`](https://github.com/daanialmirza5/outliers-briefready/commit/7b09b55) |
| ✅ | Docker Compose, GitHub Actions, Vercel | [`496677c`](https://github.com/daanialmirza5/outliers-briefready/commit/496677c), [`0cba030`](https://github.com/daanialmirza5/outliers-briefready/commit/0cba030) |

## The three improvements named in Round 1

| | Improvement | Status |
|---|---|---|
| ✅ | 1. Client-reply loop | **Done in Round 2** ([`d8d1bd4`](https://github.com/daanialmirza5/outliers-briefready/commit/d8d1bd4), [`fd1025d`](https://github.com/daanialmirza5/outliers-briefready/commit/fd1025d), [`3431502`](https://github.com/daanialmirza5/outliers-briefready/commit/3431502)) |
| ◐ | 2. Domain packs and "my usual questions" | 3 packs built; specialised packs for branding, content, app and dashboard, plus user questions, planned for Round 3 |
| ◐ | 3. Hinglish and multilingual | Hinglish done in Round 2; Devanagari Hindi and other languages planned for Round 3 |

## Not done yet

See the "Not done yet" section of [CHANGES.md](CHANGES.md): user testing with friends, the 60-request set, a required note on manual confirmations, and AI mode on the live site.
