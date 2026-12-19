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

## Round 3: the three improvements named in Round 2

| | Improvement | Commits | How it is proved |
|---|---|---|---|
| ✅ | 1. Domain packs | [`9593cc3`](https://github.com/daanialmirza5/outliers-briefready/commit/9593cc3), [`6da84d7`](https://github.com/daanialmirza5/outliers-briefready/commit/6da84d7) | `tests/test_domain.py`, `evals/holdout-packs.yaml`, browser test: logo request |
| ✅ | 1. "My usual questions" | [`89cb3d7`](https://github.com/daanialmirza5/outliers-briefready/commit/89cb3d7), [`95f64f3`](https://github.com/daanialmirza5/outliers-briefready/commit/95f64f3) | `tests/test_custom.py`, browser test: saved once, asked again |
| ✅ | 2. Hindi and Marathi | [`e5866d4`](https://github.com/daanialmirza5/outliers-briefready/commit/e5866d4), [`b23c371`](https://github.com/daanialmirza5/outliers-briefready/commit/b23c371), [`3262dc4`](https://github.com/daanialmirza5/outliers-briefready/commit/3262dc4) | `tests/test_indic.py`, `evals/holdout-hindi.yaml`, browser test: Hindi request |
| ✅ | 3. Scope-change guard | [`f96b3e7`](https://github.com/daanialmirza5/outliers-briefready/commit/f96b3e7), [`70afc60`](https://github.com/daanialmirza5/outliers-briefready/commit/70afc60), [`76740d8`](https://github.com/daanialmirza5/outliers-briefready/commit/76740d8) | `tests/test_scope.py`, `evals/scope-followups.yaml`, browser test: agree, check, accept as v2 |
| ✅ | Fix: pasted HTML | [`712e818`](https://github.com/daanialmirza5/outliers-briefready/commit/712e818) | `tests/test_html_paste.py`, browser test |
| ✅ | Fix: hand over between AI models | [`7a19afa`](https://github.com/daanialmirza5/outliers-briefready/commit/7a19afa) | `tests/test_llm_fallback.py` |
| ✅ | Fix: a restated job is not a goal | [`4aea8aa`](https://github.com/daanialmirza5/outliers-briefready/commit/4aea8aa) | `tests/test_ai_goal.py` |
| ✅ | Fix: rough edges a first-time user could hit | [`5be2307`](https://github.com/daanialmirza5/outliers-briefready/commit/5be2307), [`ba7c863`](https://github.com/daanialmirza5/outliers-briefready/commit/ba7c863) | `e2e/robust.mjs`, 17 checks on the live site |
| ✅ | Fix: a request lost on the network is sent again | [`5547912`](https://github.com/daanialmirza5/outliers-briefready/commit/5547912) | `e2e/robust.mjs` |
| ✅ | Fix: a slow AI provider ends in a rules brief | [`724f1f6`](https://github.com/daanialmirza5/outliers-briefready/commit/724f1f6) | `tests/test_llm_fallback.py` |

The Round 1 plan also named a client-reply loop. It shipped in Round 2 ([`d8d1bd4`](https://github.com/daanialmirza5/outliers-briefready/commit/d8d1bd4), [`fd1025d`](https://github.com/daanialmirza5/outliers-briefready/commit/fd1025d), [`3431502`](https://github.com/daanialmirza5/outliers-briefready/commit/3431502)).

## Not done yet

See "Still open" in [CHANGES.md](CHANGES.md).
