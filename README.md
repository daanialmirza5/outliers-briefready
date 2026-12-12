# BriefReady

Turn a vague client request into a clear brief you can trust.

Paste a message like *"Need a modern website for my cafe quickly, budget is flexible"*. BriefReady shows:

- what the client **confirmed**, with their exact words quoted
- what is **unclear** ("modern", "quickly", "flexible"), with what each word could mean
- what is **missing**: the decisions the project needs that the client never mentioned

You get an editable brief, a deliverables checklist and the questions to send back. Nothing in the brief is a guess: every filled-in line is checked against the client's own words, and everything else says **To be confirmed**.

**Live app:** https://outliers-briefready.vercel.app (no login)
**API docs:** https://outliers-briefready-api.vercel.app/docs

Built solo by Daanial Baig (Team Outliers) for Round 2 of the We Code Coders hackathon.

![The review screen: the client's message with highlighted quotes, findings grouped by label, and the editable brief](docs/screenshots/review.png)

## What you can do

**Review a request**
- Paste a message, or dictate one in English or Hindi. Ctrl+Enter starts the review. Four written sample requests let you try it in one click.
- Or **import** the conversation: a WhatsApp chat export (Android or iPhone), copied WhatsApp messages, an email (.eml), a Word file or a PDF. Files are read in your browser and never uploaded. For a chat, pick who the client is; only their messages are kept, without names or times.
- Or **share it from WhatsApp**: install BriefReady on Android (**Install app**, or Add to Home screen) and it appears in the share sheet. Share a message, or use *Export chat*, and it opens with the text in the box. The service worker hands the file to the page; nothing is uploaded.
- Watch the pipeline run step by step: mask personal details, detect the project type, extract, verify every quote, label, rank and write.
- See the original message highlighted:
  - green for confirmed, yellow for unclear
  - hover an item to light up its quote; click a highlight to jump to the item
- Change the project type if the guess was wrong, and the request is reviewed again.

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
- **Works without AI.** The rules engine alone produces the full brief. With an AI key, an AI extractor runs in parallel; its quotes go through the same verifier and are re-asked once if they fail.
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

The dev-set fixes were made while looking at those cases, so the held-out column is the honest number. Misses go the safe way: a stated detail left as a question, not a guess presented as fact. Full reports: [docs/EVAL.md](docs/EVAL.md) and [docs/EVAL-holdout.md](docs/EVAL-holdout.md).

## Run it locally

**Docker (simplest):**

```bash
docker compose up --build          # http://localhost:3000, rules-only mode, no keys needed
```

If ports 3000 or 8000 are taken: `API_PORT=8010 WEB_PORT=3010 docker compose up --build`.

**Without Docker:**

```bash
# API (Python 3.12, uv)
cd services/api
uv sync
uv run uvicorn briefready.app:app --reload --port 8000

# Web (Node 22)
cd apps/web
npm install
API_URL=http://localhost:8000 npm run dev
```

**Optional extras** (copy `services/api/.env.example` to `services/api/.env`):

- **AI extraction:** set `GEMINI_API_KEY`, `GROQ_API_KEY`, `ANTHROPIC_API_KEY` or `OLLAMA_BASE_URL`. They are tried in that order.
- **Neo4j:** set `NEO4J_URI` and `NEO4J_PASSWORD`, then seed once:
  ```bash
  cd services/api && python ../../graph/seed.py
  ```
  Or run a local database with `docker compose --profile graph up`.
- **Langfuse tracing of AI calls:** set `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY`.

## Tests

```bash
cd services/api
uv run ruff check . && uv run pytest -q              # 67 tests; 3 need a Neo4j test database
uv run python evals/run_eval.py                      # dev-set report; fails on any invented quote
uv run python evals/run_eval.py --cases evals/holdout.yaml

cd apps/web && npx tsc --noEmit && npm run lint && npm run build

cd e2e && npm install && node happy.mjs              # browser happy path against the live site
node render-pdf.mjs                                  # rebuild the Round 2 PDF; fails on overflow
```

GitHub Actions runs lint, tests, the eval, type checks, the web build and the Docker build on every push.

## Project layout

```
apps/web/            Next.js 15 app (React 19, TypeScript, Tailwind v4, shadcn/ui, TipTap, Zustand)
services/api/        FastAPI + LangGraph brief engine
  briefready/        pipeline: extract, verify, guard, pii, graph, neo4j_graph, rank, compose, reply
  data/              decision graph, vague-word lexicon, sample requests
  evals/             labelled cases, held-out cases, eval script, promptfoo suite
  tests/             pytest + Hypothesis
graph/seed.py        Neo4j seed and vector index
e2e/                 browser happy-path test, PDF renderer
integrations/n8n/    nightly live check (optional)
docs/                architecture, changes from the plan, progress, eval reports, submission texts
docs/submission/     Outliers_BriefReady_Round2.pdf and the form answers
```

## What's next: three upgrades for Round 3

1. **Domain packs and "my usual questions".** Full decision packs for mobile apps, branding, content and dashboards, and your own standing questions asked on every brief of that type.
2. **Hindi in Devanagari.** Read requests written or dictated in Hindi script (₹२०,०००, "दो हफ्ते में"), keep the quotes in the client's script, and write the brief in English.
3. **Scope-change guard.** Mark a brief as agreed; every later client message is checked against it, new work and changed points are flagged with quotes, and a polite change-request message is drafted.

Details and success measures: [docs/submission/05-round3-improvements.md](docs/submission/05-round3-improvements.md).

## Honest notes

- **Test data:** all test requests in this repo are written examples, not real client messages.
- **User testing:** testing with friends has not been run yet. [docs/USER-TESTING.md](docs/USER-TESTING.md) holds the plan and an empty results table.
- **The live site runs rules-only, with the bundled decision graph.**
  - No AI key or hosted Neo4j was set.
  - The UI says this under "How this was made".
  - The AI path and Neo4j are built and tested locally.
- **Name masking:** personal names are not masked; only structured details are (phone numbers, emails, UPI IDs, cards, Aadhaar, PAN, IFSC).
- Differences from the Round 1 plan are listed in [docs/CHANGES.md](docs/CHANGES.md).
- **AI use:** AI coding assistants were used to help write code and docs during the build. Every change was reviewed and committed by the author.

## Licence

MIT. See [LICENSE](LICENSE).
