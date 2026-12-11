Completed features (all live at https://outliers-briefready.vercel.app, no login):

Core workflow
- Paste a client request (or dictate it in English or Hindi) and get a review in about 2 seconds
- Every point labelled Confirmed, Unclear or Missing
- Confirmed and Unclear items quote the client's exact words; each quote is checked in code against the original text
- Unclear items explain why and offer "could mean…" options to pick from
- Missing items come from a decision graph of what each project type needs, with why each one matters
- The original request shown with colour highlights, linked both ways to the items
- Editable brief (rich-text editor); anything not confirmed reads "To be confirmed"
- Deliverables checklist: tick, edit, add, remove
- Up to 7 client questions ranked by what blocks the quote most, in Friendly, Formal or Hinglish tone; edit, drag to reorder, add your own
- Copy the brief as Markdown or plain text, copy questions as a WhatsApp message, download .md, print / save as PDF

Beyond the core
- Client-reply loop: paste the client's answer; answers are matched to the questions, settled points move to Confirmed quoting the reply, and a "What changed" panel lists every change (vague answers stay open)
- Decision map: every decision the project needs, what depends on what, and which milestones (Quote, Design, Build, Launch) are still blocked
- Read-only share link: the brief travels inside the link, never stored on a server
- "I know this" to fill a missing decision yourself (marked "added by you"); relabel, edit or remove any item
- Readiness score ("x% ready to quote"), project-type override, last 10 drafts saved in the browser, command palette (Ctrl+K), dark mode, keyboard and screen-reader support
- Hinglish understanding ("jaldi chahiye", "simple sa", "budget kam hai", "2 hafte mein")

Safety and privacy
- Assumption firewall: the brief can only be built from verified, confirmed items (enforced by types and a property-based test)
- Phone numbers, emails, UPI IDs, cards, Aadhaar, PAN and IFSC masked before any AI step
- Prompt-injection text flagged and ignored ("ignore previous instructions… budget 10 lakh" does not become a budget)
- Nothing stored on the server; rate limiting; CORS restricted to the web app

Engineering
- 8-stage LangGraph pipeline (rules and AI extraction in parallel, verify → retry loop), works fully without AI
- Neo4j decision graph with a native vector index and seed script; bundled copy as fallback
- 52 API tests, an evaluation harness with a dev set and a held-out set, a browser end-to-end test, promptfoo checks for the AI prompt, an n8n nightly live check
- GitHub Actions CI, Docker Compose, deployed on Vercel
