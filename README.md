# BriefReady

[![CI](https://github.com/daanialmirza5/outliers-briefready/actions/workflows/ci.yml/badge.svg)](https://github.com/daanialmirza5/outliers-briefready/actions/workflows/ci.yml)

Turn a vague client request into a clear brief you can trust.

Paste a message like *"Need a modern website for my cafe quickly, budget is flexible"*. BriefReady shows:

- what the client **confirmed**, with their exact words quoted
- what is **unclear** ("modern", "quickly", "flexible"), with what each word could mean
- what is **missing**: the decisions the project needs that the client never mentioned

You get an editable brief, a deliverables checklist and the questions to send back. Nothing in the brief is a guess: every filled-in line is checked against the client's own words, and everything else says **To be confirmed**.

**Live app:** https://outliers-briefready.vercel.app (no login)
**API docs:** https://outliers-briefready-api.vercel.app/docs

Built solo by Daanial Baig (Team Outliers) for the We Code Coders TryHackingMe hackathon. Round 3 (The Final Build) added Hindi and Marathi, four domain packs, your own usual questions, and the scope-change guard.

![The review screen: the client's message with highlighted quotes, findings grouped by label, and the editable brief](docs/screenshots/r3-review.png)

## What you can do

**Review a request**
- Paste a message, or dictate one in English, Hindi or Marathi. Ctrl+Enter starts the review. Four written sample requests let you try it in one click.
- Or **import** the conversation: a WhatsApp chat export (Android or iPhone), copied WhatsApp messages, an email (.eml), a Word file or a PDF. Files are read in your browser and never uploaded. For a chat, pick who the client is; only their messages are kept, without names or times.
- Or **share it from WhatsApp**: install BriefReady on Android (**Install app**, or Add to Home screen) and it appears in the share sheet. Share a message, or use *Export chat*, and it opens with the text in the box. The service worker hands the file to the page; nothing is uploaded.
- Watch the pipeline run step by step: mask personal details, detect the project type, extract, verify every quote, label, rank and write.
- See the original message highlighted:
  - green for confirmed, yellow for unclear
  - hover an item to light up its quote; click a highlight to jump to the item
- Change the project type if the guess was wrong, and the request is reviewed again.

**Read Hindi and Marathi**
- A client can write in Devanagari, Hinglish, English, or a mix. ₹२०,००० becomes ₹20,000 and "दो हफ्ते में" becomes "Within 2 weeks".
- Quotes stay in the client's own script. The brief is written in English.

![A request in Hindi: quotes in Devanagari, the brief in English](docs/screenshots/r3-hindi.png)

**Get the right questions for the job**
- Six packs: website, mobile app, branding, content, dashboard and general. A logo request is asked about logo versions, ownership and source files, not about pages and hosting.
- **My usual questions:** save the questions you always ask (a GST invoice, brand fonts). They are asked on every brief of that type and shown on the map. They are saved in your browser.

**Catch contradictions before you quote**
- If the client gives two budgets or two deadlines, asks for a feature and also rules it out, or names more pages than the page count, both statements are shown side by side under **Check before quoting**.
- Neither value enters the brief until one is chosen, and the clash becomes the first question to the client.
- A small budget next to work that usually costs more (online payments, logins, an app) is flagged for you, without changing the client's words.

![A contradiction: two deadlines, and a feature both wanted and ruled out](docs/screenshots/conflicts.png)

**Fix the findings**
- Relabel, edit or remove any item.
- Fill a missing decision with "I know this". It is marked "(added by you)".
- Pick one of the "could mean…" options to settle an unclear word.

**Write the brief and the questions**
- Edit the brief in a rich-text editor. Unknown fields read "To be confirmed".
- Tick, edit, add or remove checklist items.
- Up to 7 client questions, ranked by what blocks the quote most. Each comes in Friendly, Formal or Hinglish. Edit them, drag to reorder, add your own, and copy one or all as a WhatsApp message.

**Let the client answer in a few taps**
- Copy an **answer link** and send it. The client opens a simple page on their phone, taps an option for each question (or types their own), and sends the answers back on WhatsApp as a numbered message.
- Paste that message into **Client replied** and the brief updates. The questions travel inside the link; nothing is stored on a server.

<img src="docs/screenshots/answer-form.png" alt="The client's answer page on a phone: tap-to-answer choices and a Send on WhatsApp button" width="300">

**When the client replies**
- Paste their answer, numbered or free text. Answers are matched to your questions.
- Settled points move to Confirmed, quoting the reply.
- A "What reply N changed" panel lists every change.
- Vague answers stay open.
- Answers numbered against the wrong question are not forced into the wrong field.

![After the client's reply: what changed, quoted from the reply](docs/screenshots/reply.png)

**Protect the agreed scope**
- Mark the brief as agreed. Paste any later message into the **Scope** tab to check it against that version.
- It shows new work, changed points (old value → new value, both quoted), removals, and what was already agreed. "One small thing…" is flagged even when the feature itself is not recognised.
- It drafts a polite change request. You fill in [extra cost] and [extra days]; BriefReady never guesses a price.
- When the client agrees, the brief becomes version 2 and the history is kept.

<img src="docs/screenshots/r3-scope.png" alt="The Scope tab: new work, a changed launch date, a removed page and a drafted change request" width="420">

**See what the project still needs**
- The **Map** tab shows every decision the project type needs and what depends on what.
- It also shows which milestones (Quote, Design, Build, Launch) are still blocked, and by which decisions.

**Share and keep**
- Copy the brief as Markdown or plain text, download `.md`, or print to PDF.
- Copy a **read-only link**. The brief travels inside the link itself and is never stored on a server.
- The last 10 drafts are kept in your browser. Ctrl+K opens the command palette.
- Dark mode, keyboard access and screen-reader labels throughout.

## How it works

```
paste → intake → classify → extract (rules ‖ AI) → verify → conflicts → label + gaps → rank → compose
```

- **Quote or it didn't happen.** Every item stores the exact character span it came from. A verifier checks each quote against the original text (exact, then normalised, then fuzzy ≥ 95%) and rejects anything else.
- **Assumption firewall.** The brief writer only accepts a `ConfirmedItem` type, so an unclear or unverified value cannot reach the brief. A Hypothesis property test checks this for random inputs.
- **Contradictions are caught, not averaged.** Confirmed items from the same message are compared: budgets by rupee range, deadlines by date, features by "wanted" against "not needed", and page counts against the pages listed. Both sides of a clash become Unclear.
- **Missing is a lookup, not a guess.** A decision graph (Neo4j, with a bundled copy as fallback) lists what each project type needs. Any decision with no verified item is Missing.
- **Works without AI.** The rules engine alone produces the full brief. With an AI key, an AI extractor runs in parallel; its quotes go through the same verifier and are re-asked once if they fail. If one model is rate limited, the next one takes over, and the rules engine is the last resort.
- **Exact quotes in any script.** Devanagari digits map one to one onto 0–9, so the rules run on a same-length copy of the text and every quote is cut from the original.
- **The scope guard uses rules only**, so the same message always gives the same answer.
- **Private and safe by default:**
  - phone numbers, emails, UPI IDs and similar details are masked before any AI call
  - prompt-injection text is flagged and never obeyed
  - nothing is stored on the server

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Accuracy

All test requests are **written examples**, labelled by hand before each first run.

| | Dev set (20 requests + 4 replies) | Held-out set (12 requests) |
|---|---|---|
| Project type correct | 100% | 83% |
| Stated details found (recall) | 84% first run → 100% after fixes | **71%** |
| Confirmations that were really stated (precision) | 92% → 98% | **96%** |
| Vague wording flagged | 83% → 100% | **73%** |
| Quotes that match the client's words exactly | 100% | 100% |
| Unclear points left as "To be confirmed" | 100% | 100% |

**Round 3 sets.** Written and labelled on 15 December, before any Round 3 code. First runs are kept unedited.

| Set | Before | First run | Now |
|---|---|---|---|
| Hindi and Marathi, 16 requests: recall / precision | not supported | 89% / 98% | 89% / 98% (with AI: 97% / 93%) |
| Domain packs, 16 requests: recall / precision | 42% / not compared | 92% / 95% | 94% / 96% (same with AI) |
| Domain packs: questions a professional would ask | 28 of 55 | 53 of 55 | 53 of 55 |
| Scope guard, 25 follow-ups: new-work precision / recall | new feature | 71% / 67% | 77% / 67% |
| Invented quotes, all three sets | | 0 of 193 | 0 |

Every miss is listed in [docs/EVAL-round3.md](docs/EVAL-round3.md).

The dev-set fixes were made while looking at those cases, so the held-out column is the honest number for the Round 2 sets. Misses go the safe way: a stated detail left as a question, not a guess presented as fact. Full reports: [docs/EVAL.md](docs/EVAL.md) and [docs/EVAL-holdout.md](docs/EVAL-holdout.md).

## Run it locally

**Docker (simplest):**

```bash
docker compose up --build          # http://localhost:3000, rules-only mode, no keys needed
```

If ports 3000 or 8000 are taken: `API_PORT=8010 WEB_PORT=3010 docker compose up --build`.

**Without Docker:**

```bash
# Terminal 1: API (Python 3.12, uv)
cd services/api
uv sync
uv run uvicorn briefready.app:app --reload --port 8000

# Terminal 2: web (Node 22), from the project folder
cd apps/web
npm install
API_URL=http://localhost:8000 npm run dev                 # macOS, Linux
$env:API_URL="http://localhost:8000"; npm run dev          # Windows PowerShell
```

Open http://localhost:3000 and choose one of the sample requests.

**Optional extras** (copy `services/api/.env.example` to `services/api/.env`):

- **AI extraction:** set `GEMINI_API_KEY`, `GROQ_API_KEY`, `ANTHROPIC_API_KEY` or `OLLAMA_BASE_URL`. They are tried in that order. `GROQ_MODEL` can list several models, separated by commas.
- **Neo4j:** set `NEO4J_URI` and `NEO4J_PASSWORD`, then seed once:
  ```bash
  cd services/api && python ../../graph/seed.py
  ```
  Or run a local database with `docker compose --profile graph up`.
- **Langfuse tracing of AI calls:** set `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY`.

## Tests

```bash
cd services/api
uv run ruff check . && uv run pytest -q              # 133 tests; 3 need a Neo4j test database
uv run python evals/run_eval.py                      # dev-set report; fails on any invented quote
uv run python evals/run_eval.py --cases evals/holdout.yaml        # also holdout-hindi.yaml, holdout-packs.yaml
uv run python evals/run_scope_eval.py                # scope guard

cd apps/web && npx tsc --noEmit && npm run lint && npm run build

cd e2e && npm install && node happy.mjs              # 20-step browser test against the live site
node robust.mjs                                      # 17 checks: odd input, double submits, refreshes, broken links, lost requests
```

GitHub Actions runs lint, tests, all the evals except the Round 2 held-out set, type checks, the web build and the Docker build on every push.

## Project layout

```
apps/web/            Next.js 15 app (React 19, TypeScript, Tailwind v4, shadcn/ui, TipTap, Zustand)
services/api/        FastAPI + LangGraph brief engine
  briefready/        pipeline: extract, verify, guard, pii, graph, neo4j_graph, rank, compose, reply,
  data/              decision graph, vague-word lexicon, sample requests
  evals/             labelled cases, held-out sets, first runs, eval scripts, promptfoo suite
  tests/             pytest + Hypothesis
graph/seed.py        Neo4j seed and vector index
e2e/                 browser tests (full workflow, errors and misuse)
integrations/n8n/    nightly live check (optional)
docs/                architecture, changes from the plan, progress, eval reports
```

## Round 3: the three promised improvements, delivered

| Promised in Round 2 | Status | Where |
|---|---|---|
| Domain packs and "my usual questions" | Live | `domain.py`, `data/decision-graph.yaml`, Questions tab |
| Hindi and multilingual understanding | Live: Hindi, Marathi and mixed script | `indic.py` |
| Scope-change guard | Live | `scope.py`, `POST /scope-check`, Scope tab |

What changed from the plan, and why: [docs/CHANGES.md](docs/CHANGES.md).

## Roadmap

The two weakest points come first: no testing with real users yet, and a scope guard that finds 67% of new work.

| When | What | For whom | Done when |
|---|---|---|---|
| **January 2027** | **Test with real users.** Five sessions on freelancers' own client messages, and a new test set from messages they agree to share, anonymised | Freelancers who get work on WhatsApp | The results in [docs/USER-TESTING.md](docs/USER-TESTING.md) and the first scores on real messages are published |
| **February 2027** | **Catch more extra work.** AI suggests new work that the rules miss, with the same exact-quote check | Freelancers with an agreed job | 85% of new work is found, with flags at least as accurate as today (77%) |
| **March 2027** | **Reply in the client's language.** Questions and the answer page in Hindi and Marathi script, checked by native speakers | Clients who do not write in English | A Hindi speaker completes the answer page without help |
| **April 2027** | **From brief to quote.** A quote page built from the agreed checklist, with the freelancer's own rates and GST | Freelancers who write quotes by hand | A quote can be sent without opening another app |
| **Later** | **Small agencies.** Optional accounts, shared question packs and client history | Teams of 2 to 10 | Starts only if at least 3 teams ask for it |

One rule never changes: nothing enters a brief without the client's own words behind it.
## Honest notes

- **Test data:** all test requests in this repo are written examples, not real client messages.
- **User testing:** testing with friends has not been run yet. [docs/USER-TESTING.md](docs/USER-TESTING.md) holds the plan and an empty results table.
- **The live site runs with AI on**, using open models on Groq's free tier. When the quota runs out, the rules engine writes the brief. "How this was made" shows which mode was used.
- **The live site uses the bundled decision graph.** Neo4j is built and tested locally; no hosted Neo4j is set.
- **The scope guard misses some new work** (67% recall). Read the message too.
- **Usual questions and agreed versions stay in one browser.** Clearing its data removes them.
- **Name masking:** personal names are not masked; only structured details are (phone numbers, emails, UPI IDs, cards, Aadhaar, PAN, IFSC).
- Differences from the Round 1 plan are listed in [docs/CHANGES.md](docs/CHANGES.md).
- **AI use:** Claude Code (Anthropic) was used to help write code, tests and docs. The author directed the work and is responsible for it. At runtime the app uses open models hosted by Groq.

## Licence

MIT. See [LICENSE](LICENSE).
