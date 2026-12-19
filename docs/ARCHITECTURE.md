# Architecture

BriefReady has two deployable parts: a Next.js web app and a FastAPI brief engine. Both run on Vercel. Drafts live only in the browser, and the server stores nothing.

```mermaid
flowchart LR
  subgraph Browser
    UI["Next.js app<br/>paste · review · edit · copy<br/>drafts in localStorage"]
  end
  subgraph Web["Vercel: web"]
    RH["Route handlers<br/>/api/analyze · /api/recompose<br/>/api/reply · /api/scope-check<br/>/api/graph/:type"]
  end
  subgraph API["Vercel: Python API"]
    P["LangGraph pipeline"]
    G["Decision graph<br/>Neo4j or bundled YAML"]
  end
  AI["AI provider (optional)<br/>Gemini · Groq · Claude · Ollama"]
  LF["Langfuse (optional)"]
  UI -->|same origin| RH --> P
  P --> G
  P -.->|masked text only| AI
  P -.-> LF
```

The browser only talks to its own origin. The route handlers forward to the API, so the API address is never exposed and there is no CORS to manage. Each request is capped at a set size and times out after 28 s.

## The pipeline

```mermaid
flowchart LR
  A[intake] --> B[classify]
  B --> C1[extract_rules]
  B --> C2[extract_ai]
  C1 --> D[verify]
  C2 --> D
  D -->|AI quotes failed, first time| R[retry_ai] --> D
  D --> X[conflicts] --> E[label_gaps] --> F[rank] --> H[compose]
```

| Stage | What it does | Where |
|---|---|---|
| intake | Keep only the visible text of pasted HTML. Normalise Unicode and spacing. Mask phone numbers (including +91), emails, URLs, UPI IDs, card numbers, Aadhaar, PAN and IFSC. Flag prompt-injection text. | `pii.py`, `guard.py`, `text.py` |
| classify | Pick website / mobile app / branding / content / dashboard / general by weighted keywords. The user can override it. | `graph.py` |
| extract_rules | Regex and lexicon rules: money and ranges, dates and durations, page counts and sitemaps, features (including exclusions), approvers, hedges ("maybe"), vague words in English, Hinglish, Hindi and Marathi; pack-specific details such as logo versions or data sources | `extract.py`, `indic.py`, `domain.py`, `data/lexicon.yaml` |
| extract_ai | Only when a key is set. Sends the *masked* text inside delimiters and asks for JSON items with quotes. The prompt tells the model the text is data. Models are tried in turn when one fails or is rate limited. A "goal" that only restates the job is dropped. | `ai_extract.py`, `llm.py` |
| verify | Every quote must exist in the original: exact, then normalised, then RapidFuzz ≥ 95 re-anchoring. Anything else is rejected. Findings quoted from an injection sentence are dropped. | `verify.py`, `guard.py` |
| retry_ai | If AI quotes were rejected, ask once more, saying which quotes failed | `pipeline.py` |
| conflicts | Compare Confirmed items from the same text. Budgets whose rupee ranges don't overlap, deadlines more than 7 days apart, a feature both wanted and ruled out, a page count below the pages listed: every side becomes Unclear with a shared `conflict` id, so none reaches the brief. On recompose, a side the user chose (or deleted) settles the group. A small budget next to heavy features is returned as a separate risk note. | `conflicts.py` |
| label_gaps | Every decision in the project's pack that has no verified item becomes **Missing**, with why it matters | `gaps.py` |
| rank | Score = impact × uncertainty + 0.05 × number of dependent decisions; a contradiction adds 1 so it is asked first. Keep the top 7, in three tones, each with tap-to-answer options for the client's answer link. | `rank.py` |
| compose | Build the brief and checklist from `ConfirmedItem`s only. Every other field prints "To be confirmed". | `compose.py` |

Each stage's timing is returned to the UI ("How this was made"), along with the mode (rules or AI) and the graph source (Neo4j or bundled).

## The assumption firewall

`compose()` accepts `ConfirmedItem`, a Pydantic type that refuses to be built from an Unclear or unverified item. The brief cannot print a guess, because the type system won't let one in. `tests/test_firewall.py` runs a Hypothesis property test over random items: no value that isn't verified and Confirmed ever appears in the brief.

## The decision graph

```
(:ProjectType)-[:REQUIRES {order}]->(:Decision {key, label, why, impact, embedding})
(:Decision)-[:DEPENDS_ON]->(:Decision)
(:Decision)-[:BLOCKS]->(:Milestone {Quote | Design | Build | Launch})
(:Decision)-[:ASKED_BY]->(:Question {tone, text})
```

- `data/decision-graph.yaml` is the source.
- `graph/seed.py` loads it into Neo4j and creates the `decision_embedding` vector index.
- `briefready/neo4j_graph.py` serves the same interface as the bundled graph. Its `match_decisions()` runs `db.index.vector.queryNodes` and keeps only decisions in this project's pack. The AI path uses this to map a phrase it found ("menu changes every week") to a decision (*Content updates after launch*).
- `get_graph()` uses Neo4j when `NEO4J_URI` and `NEO4J_PASSWORD` are set and the database is reachable. Otherwise it falls back to the bundled copy and retries after 60 s. `tests/test_neo4j_graph.py` checks that both sources produce the same brief.

Embeddings are a deterministic 256-dimension hashing embedding (`embed.py`), so seeding and querying need no model download or key.

### Packs and usual questions

There are six packs: website (16 decisions), mobile app (16), branding (15), content (15), dashboard (14) and general (11), drawn from 36 decisions. `domain.py` holds the extractors for the four packs added in Round 3, and `gaps.py` keeps pack-only findings out of other project types.

A user's saved question arrives with the request as `custom`. `with_custom()` returns a view of the graph that includes it as one more decision, so gaps, ranking, the map, the answer link and the reply loop treat it like any other. The shared graph is not changed. A keyword match makes the point Unclear, never Confirmed.

## Hindi and Marathi

- **Digits:** Devanagari digits map one to one onto 0–9. The rules run on this "shadow" text, which has the same length and offsets as the original, and every quote is cut from the original.
- **Word boundaries:** Python's `\b` splits Hindi words at vowel signs, so the patterns in `indic.py` use their own boundaries.
- **Spelling:** the nukta is optional (हफ्ते and हफ़्ते match), and both nasal marks are accepted.
- **Output:** values are in English with 0–9 digits; quotes stay in the client's script.

## The scope-change guard

`POST /scope-check` takes the agreed request, replies and items, and the new message. It runs the extractors over the message and compares the result with the agreed, confirmed points:

| Flag | Meaning |
|---|---|
| `new_work` | Not in the agreed brief |
| `change` | An agreed value is different now; both values are quoted |
| `removal` | An agreed point is dropped |
| `in_scope` | Already agreed, no action needed |
| `unclear_ask` | Sounds like an add-on ("one small thing"), even if the feature is not recognised |

It returns a drafted change request in three tones, with placeholders for cost and days. It uses rules only. Agreed versions and their history are kept in the browser.

## The client-reply loop

`POST /reply` takes the original request, the current items, earlier replies, the new reply, and the questions in the order they were sent.

1. Numbered answers ("1. …") are matched to the questions by position. Then:
   - **If an extractor already understood the answer** for the field that was asked, its more precise value is kept.
   - **If the answer is clearly about a different field** (more than half of it explained by findings about something else), it is not forced onto the wrong question.
   - **If it's a yes or no**, it counts only when the question was a yes/no question.
   - **If it's a short answer with only vague words** ("something nice and modern"), the point stays open.
2. The normal extractors also run over the whole reply, which catches free-text answers ("budget is 40k, need it by 20 Jan").
3. Every new finding quotes the reply (`Quote.doc` = reply number), so the same verifier and firewall apply.
4. The response lists every change: answered, clarified, updated, added or still open.

## Privacy and safety

- **Storage:** nothing is stored on the server. Drafts are in `localStorage` and can be deleted from the Drafts panel.
- **Share links:** the brief is compressed into the URL fragment (`#b=`), which browsers never send to the server. The shared page renders through the editor's schema, so pasted HTML cannot run.
- **AI calls:** personal details are masked before any AI call. The AI sees `[PHONE_1]`, never the number. This is checked by `evals/promptfoo`.
- **Prompt injection:** it is flagged in the UI, and nothing quoted from an injection sentence becomes a finding.
- **Limits:** a per-IP rate limit (30 requests a minute), request size limits, and CORS restricted to the web origin.

## Quality checks

| Check | Command | Runs in CI |
|---|---|---|
| Lint (ruff) | `uv run ruff check .` | yes |
| Unit and property tests (pytest, Hypothesis) | `uv run pytest -q` | yes (Neo4j tests skip without a database) |
| Evaluation, which fails on any invented quote, filled-in Unclear or safety miss | `uv run python evals/run_eval.py` | yes |
| Round 3 sets | `run_eval.py --cases evals/holdout-hindi.yaml`, `holdout-packs.yaml`, `run_scope_eval.py` | yes |
| Types, lint and build (web) | `npx tsc --noEmit`, `npm run lint`, `npm run build` | yes |
| Docker images | `docker compose build` | yes |
| Browser happy path | `cd e2e && node happy.mjs [url]` | run by hand against the live site |
| AI prompt regressions | `npx promptfoo eval` in `services/api/evals/promptfoo` | needs an AI key |
| Nightly live check | `integrations/n8n/nightly-check.json` | optional, in n8n |
