Changes made to the original plan (full list with reasons: docs/CHANGES.md in the repo)

Moved earlier
- The client-reply loop was planned as Round 3 improvement 1. It is built and live in Round 2, because the workflow felt unfinished without the step right after sending the questions. Our Round 3 list therefore has a new third item (scope-change guard).
- The "if time allows" graph view is built as the Map tab.
- Hinglish (planned for Round 3) is partly done in Round 2; Devanagari Hindi stays in Round 3.
- The conflict detector, listed as not done in our first draft of this page, is now built: contradictions in the client's words become one pointed question and stay out of the brief.

Added
- Client answer link: tap-to-answer page for the client that sends a numbered WhatsApp reply the reply loop reads.
- Import of WhatsApp chats, emails, Word and PDF files, read in the browser.
- Installable web app (manifest, service worker) with an Android share target: share a WhatsApp message or exported chat straight into BriefReady.
- Read-only share link (brief inside the URL fragment, no server storage), voice dictation in English or Hindi, readiness score, and an evaluation harness with a held-out set.

Changed, with reasons
- LiteLLM → a small OpenAI-compatible client with provider fallback (all providers speak the same API; keeps the serverless bundle small).
- Microsoft Presidio → personal-data recognisers written in code (Presidio's NER model is too big for serverless). Gap: names are not masked.
- spaCy sentence splitting → a light splitter that keeps exact character offsets.
- bge-small embeddings → a deterministic hashing embedding (no model download, no key); the Neo4j vector index works the same.
- Project type by keywords instead of embeddings; the user can override it.
- Vercel + Render → Vercel for both, to avoid Render's cold starts for judges.
- Neo4j is built and tested locally; the live site uses the bundled graph copy because no hosted Neo4j credentials were set (the plan's own fallback). It switches on with two environment variables.
- Playwright → puppeteer-core with an installed browser, same happy path.
- 2 decision packs planned for Round 2 → 3 built (website, software, general).

Not done yet
- User interviews and the usability test with friends (template ready, no results invented).
- The 60-request labelled set (built: 20 dev + 12 held-out + 4 replies, all written examples).
- A required note on manual confirmations, and contradictions that involve a vague word ("ASAP" next to a date still shows as two findings).
- AI mode on the live site (no key set; the AI path is built and tested with promptfoo when a key is present).
