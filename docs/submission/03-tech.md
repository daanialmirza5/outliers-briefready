Technology and implementation details

Frontend (apps/web)
- Next.js 15 (App Router), React 19, TypeScript (strict), Tailwind CSS v4, shadcn/ui on Base UI, lucide icons, Motion
- TipTap (ProseMirror) for the editable brief; Zustand with persist for drafts in localStorage; dnd-kit for drag-to-reorder; sonner toasts; next-themes; cmdk command palette
- lz-string for share links and the client answer link (compressed into the URL fragment, so nothing reaches a server); Web Speech API for dictation (en-IN, hi-IN)
- File import in the browser: WhatsApp chat parser (Android, iPhone and copied formats), .eml (plain-text part, quoted thread removed), .docx unzipped with the built-in DecompressionStream, PDF text via pdfjs-dist loaded on demand
- Next.js route handlers proxy to the API, so the browser only talks to its own origin

Backend (services/api)
- Python 3.12, FastAPI, Pydantic v2 (strict models for every item)
- LangGraph StateGraph: intake → classify → extract (rules ‖ AI in parallel) → verify → (retry AI once if quotes fail) → conflicts → label + gaps → rank → compose
- Conflict detector: compares confirmed items from the same text (budgets as rupee ranges, deadlines as dates, wanted vs excluded features, page count vs pages listed); every side of a clash becomes Unclear with a shared conflict id and a pointed question ranked first
- Rules engine: regex and a YAML vague-word lexicon (English + Hinglish), dateparser for dates, money and range parsing (₹, Rs, k, lakh, "25-30k"), hedge detection ("maybe", "if possible")
- Quote verifier: exact match → normalised match → RapidFuzz re-anchoring at ≥ 95%, otherwise rejected; every item keeps character offsets for the highlighter
- Assumption firewall: the composer only accepts a ConfirmedItem type; checked by a Hypothesis property test
- AI (optional): a small OpenAI-compatible client with fallback across Gemini, Groq (Llama 3.3 70B), Claude and Ollama, JSON output; Langfuse tracing when configured
- Privacy: personal-data recognisers written in code (phones incl. +91, email, URL, UPI, card, Aadhaar, PAN, IFSC) mask text before any AI call; prompt-injection guard drops anything quoted from an injection sentence
- Decision graph: Neo4j (ProjectType-REQUIRES->Decision-BLOCKS->Milestone, DEPENDS_ON, ASKED_BY->Question) with a native vector index for phrase-to-decision lookup; bundled YAML copy as automatic fallback
- Client-reply loop: numbered answers matched to questions by position, with guards for answers that belong to another field, bare yes/no, and vague answers; free-text answers caught by the extractors; every new item quotes the reply

Quality and delivery
- pytest + Hypothesis (67 tests, 3 of them against a live Neo4j), ruff
- Evaluation harness: 20 dev requests + 4 replies and a 12-request held-out set, all written examples labelled before their first run. Held-out: 96% precision, 71% recall of stated details, 100% of quotes exact, 0 invented quotes
- Browser end-to-end test (puppeteer-core, 15 steps) of paste → review → edit → copy → reply → share → map → answer link on a phone → chat import → contradiction → installable share target → mobile, run against the live site
- promptfoo suite for the AI prompt; n8n nightly check of the live engine
- GitHub Actions CI (lint, tests, eval, type check, build, Docker build), Docker Compose for one-command local runs, Vercel for both web and API
