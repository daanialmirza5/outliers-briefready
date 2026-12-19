# Changes from the plan

**Round 3 is first, then the Round 2 page as it was submitted.**

## Round 3 (17–19 December)

All three improvements named in Round 2 are built and live.

| Plan | What happened | Why |
|---|---|---|
| Domain packs for mobile app, branding, content and dashboard | Built: 18 new decisions, 36 in total, 6 packs | As planned |
| "My usual questions", saved to your own pack | Saved in the browser, for one project type or all | An account would have added a login and a database |
| Hindi, then Marathi | Both built, in text and dictation. Questions to the client go out in English or Hinglish, not in Devanagari | Reading the client correctly came first |
| Scope-change guard that reuses the reply loop, the quote check and the firewall | It reuses the extractors and the quote check, and runs on rules only | A scope decision affects money, so the same message should always give the same answer |
| Measure: fewer irrelevant questions | Still 3, the same as before. All come from one blog request that is typed as a website | Not tuned away, because the test set is never used for tuning |
| AI mode on the live site (open in Round 2) | On. Three Groq models are tried in turn, then the rules engine | Each model has its own free quota. The Round 2 default model was withdrawn by its provider |

**Problems from Round 2 that were fixed**

- Pasted HTML lost most facts, and a number inside a pasted script could be read as the budget. Only the visible text is reviewed now (`strip_html()` in `text.py`).
- "Web app … with an admin dashboard" was reviewed as a dashboard project.
- The AI could fill "Business goal" with a restatement of the job ("Website for cafe"), which hid the goal question. This is now rejected in the prompt and in code.

**Still open:** user testing with friends, a hosted Neo4j, masking of personal names, a required note on manual confirmations, and contradictions that involve a vague word.

---

# Round 2: changes from the Round 1 plan

The Round 1 plan (`Outliers_BriefReady_Round1_Plan_final.pdf`) promised a working end-to-end MVP in Round 2 and three named improvements in Round 3. This page lists every place where the build differs from that plan, and why.

## Built as planned

- **Core workflow:** paste one request, then review it beside the original wording, edit it and copy it. No login, no account.
- **Three labels**, each item shown with the client's exact words:
  - Confirmed
  - Unclear, with a reason and "could mean…" options
  - Missing, with why it matters
- **Quote verifier in code:** exact match, then normalised match, then a RapidFuzz re-anchor at 95% or above. Anything else is rejected.
- **Assumption firewall:** the brief writer only accepts a `ConfirmedItem` type. Every other field prints "To be confirmed". A Hypothesis property test checks this holds for any input.
- **LangGraph pipeline:** the planned 8 stages plus a conflict check (9 nodes). Rules and AI extraction run in parallel, and a verify → retry edge re-asks the AI once when its quotes fail.
- **Questions:** ranked by impact × uncertainty plus dependents, top 7 kept, written in three tones (Friendly, Formal, Hinglish).
- **Copying and export:** brief as Markdown or plain text, questions as a WhatsApp message, `.md` download, print / PDF.
- **Privacy and safety:**
  - drafts are kept in the browser only
  - personal details are masked before any AI call
  - a prompt-injection guard
  - a rate limit and input size limits
- **Neo4j decision graph:** `(:ProjectType)-[:REQUIRES]->(:Decision)-[:BLOCKS]->(:Milestone)` plus `DEPENDS_ON` and `ASKED_BY`, a native vector index, a seed script, and a bundled copy as fallback.
- **Quality and delivery:** pytest, Hypothesis, promptfoo, Langfuse (optional), n8n (optional), Docker Compose, GitHub Actions and Vercel.

## Moved earlier: built in Round 2 instead of Round 3

| Plan said | What happened | Why |
|---|---|---|
| **Client-reply loop** was Round 3 improvement 1 | Built and live in Round 2 (commits `d8d1bd4`, `fd1025d`, `3431502`). Numbered or free-text answers are matched to the questions. Settled items move to Confirmed with the reply quoted, and a "What reply N changed" panel lists every change. | It is the step a freelancer takes right after sending the questions, so the core workflow felt unfinished without it. Because it is done, our Round 3 list now names a different third improvement (see `docs/submission/05-round3-improvements.md`). |
| **Graph view of decision dependencies** was "if time allows" | Built as the **Map** tab. It shows the project's decisions in the order they unlock each other, each decision's status, and which milestones (Quote, Design, Build, Launch) are still blocked. | It makes the decision graph visible to the user, not just to the engine. |
| **Conflict detector** was listed as "not done yet" on 12 Dec morning | Built as a pipeline stage (`conflicts.py`, commit `44317dd`). Two budgets that don't overlap, two deadlines more than a week apart, a feature both asked for and ruled out, or a page count smaller than the pages listed: both sides become Unclear, stay out of the brief, and the clash becomes the first question. A small budget next to heavy features is flagged as a risk for the freelancer only. | A brief that quietly keeps one of two contradictory numbers is an assumption, which is exactly what the firewall exists to stop. Tests include cases that must *not* be flagged (a monthly fee next to a budget, a staged plan with two dates). |
| **Hinglish** was Round 3 improvement 3 | Partly built in Round 2. The lexicon and rules read Hinglish such as "jaldi chahiye", "simple sa", "budget kam hai", "2 hafte mein" and "photos main de dunga". | Hinglish is how many Indian clients write, so the core workflow needed it. Devanagari script and other languages stay in Round 3. |

## Added (not in the plan)

- **Read-only share link.** The brief is compressed into the URL fragment (`#b=…`), so it never reaches a server. The shared page is read-only and renders through the editor's schema, which keeps raw HTML out. A tampered link was tested and runs no script.
- **Voice dictation** in English (en-IN) or Hindi (hi-IN), using the browser's speech recognition. It works in the composer and in the client-reply box.
- **Readiness score** ("x% ready to quote") and an "I know this" button that fills a Missing item. Items filled this way are marked "(added by you)".
- **Client answer link** (commit `2168768`). Every question now carries tap-to-answer options, from the unclear item's "could mean" choices or from the decision graph. The link carries the questions in its fragment (`/answer#a=…`). The client taps or types on their phone and sends a numbered WhatsApp message, which the reply loop already reads. A test checks that picking the offered options settles all seven cafe questions (readiness 19% → 64%).
- **Import a conversation** (commit `5f9a069`). WhatsApp chat exports (Android, iPhone) and copied messages are recognised; the user picks who the client is and only that person's messages are kept, without names or times. `.eml`, `.docx` and `.pdf` files are read in the browser and never uploaded.
- **Installable app with a share target** (commit `1ca157b`). A web app manifest and a small service worker make BriefReady installable; on Android it then appears in the share sheet, so a WhatsApp message or an exported chat (a `.txt` file) opens straight in the box. The service worker hands the file to the page through a short-lived cache that is emptied at once; nothing is uploaded. Without the service worker, `/receive` forwards the text only.
- **Evaluation harness** (`services/api/evals`). It produces a report with a frozen first run, plus a separate held-out set that was never tuned on. See [EVAL.md](EVAL.md) and [EVAL-holdout.md](EVAL-holdout.md).

## Changed

| Plan | Built | Why |
|---|---|---|
| LiteLLM gateway | A small OpenAI-compatible client (`httpx`). It tries Gemini → Groq → Claude → Ollama in order and asks each for JSON output. | All four providers speak the OpenAI chat API. LiteLLM would make the Vercel Python bundle much bigger for no extra benefit. |
| Microsoft Presidio | Recognisers written in code for phone numbers (including +91), emails, URLs, UPI IDs, card numbers, Aadhaar, PAN and IFSC. | Presidio needs a spaCy NER model that is too big for a serverless function. **Gap:** personal *names* are not masked. Presidio's NER would have caught them. |
| spaCy sentence splitting | A light regex splitter that keeps exact character offsets. | Bundle size, and the highlighter needs offsets that match the original text exactly. |
| sentence-transformers (bge-small) embeddings | A deterministic 256-dimension hashing embedding (word, bigram and character-trigram features), identical at seed time and query time. | No model download on serverless and no embedding key. The Neo4j vector index works the same way with either kind of vector. |
| Project type by embedding similarity | Weighted keyword scoring. The user can switch the type, and the request is re-analysed. | Simple to test and explain, and accurate enough on the written examples (100% on the dev set, 83% on held-out). |
| Neo4j AuraDB as the live graph | Neo4j is built and tested against a local Neo4j 5.26: seed script, vector index, and tests showing a brief from Neo4j matches one from the bundled copy. **The live site uses the bundled copy**, because no AuraDB credentials were set. The UI says which source was used. | The plan's own fallback rule: if Neo4j is unreachable, use the bundled copy. Adding the two `NEO4J_*` variables on Vercel switches it on with no code change. |
| Vercel + Render | Vercel for both the web app and the API (Python runtime). | Render's free tier sleeps, and a judge's first request would wait for a cold start. |
| Playwright E2E | `puppeteer-core` driving an installed Edge or Chrome (`e2e/happy.mjs`). It runs the same paste → review → edit → copy path, then the reply, the share link, the map and mobile. | No browser download is needed, and it runs on the dev machine as-is. |
| Dark, calm interface mock-ups | A light "glass light table" by default: frosted panes over a soft glow of the three highlighter colours, with small floating 3D glass slips that show the three labels. A tuned dark mode is on a toggle. | The highlighter colours (green, yellow, rose) read best on a light page, and glowing through the glass they tie the whole screen to the three labels. Motion is minimal and stops for users who prefer reduced motion. |
| 2 packs in Round 2 (website, general) | 3 packs: website, software (used by mobile app and dashboard), and general (branding, content and anything else). | Apps and dashboards share the same decisions (platform, scope, features). The specialised packs are still Round 3. |

## Not done yet (honest gaps)

- **Interviews with 8–10 friends and the usability test with 5 friends.** These have not been run yet. `docs/USER-TESTING.md` holds the plan and an empty results table. Nothing there is invented.
- **Labelled set of 60 requests.** Built: 20 dev requests, 12 held-out requests and 4 client replies. All are written examples. No anonymised real messages from friends have been collected yet.
- **Conflicts with vague words.** The conflict detector compares concrete values only. "ASAP" next to "before Diwali" still shows as two findings (the date Confirmed, the vague word Unclear) rather than one contradiction.
- **A required note on manual confirmations** ("confirmed on call, 12 Dec"). A manual Confirmed is labelled "You" and "(added by you)", but no note is asked for.
- **`VagueTerm` nodes in Neo4j.** The vague-word lexicon lives in `data/lexicon.yaml`, not in the graph.
- **AI mode on the live site.** No AI key was set, so the live site runs rules-only and says so. The AI path, the verify → retry loop and the promptfoo suite are built, but they only run when a key is present.

## Targets from the plan, measured

| Plan target | Result |
|---|---|
| Under 15 s from paste to reviewed draft | About 2 to 3 s in the browser, including the animated pipeline (minimum 1.15 s). The engine takes a median of 7 to 10 ms in rules-only mode. |
| 0 unverified claims in the brief | Met. 0 invented quotes in 156 checked (119 dev + 37 held-out). The Hypothesis firewall test passes. |
| ≥ 90% recall of vague terms | **Held-out: 73% (8/11).** The dev set reaches 100%, but it was tuned on, so it is optimistic. |
| ≥ 85% of missing decisions found | Missing decisions come from the graph lookup, so every decision in the pack is always either covered or listed as Missing. The open question is whether the right decision gets *covered*: held-out recall of stated details is **71% (17/24)**, with **96% precision**. |
