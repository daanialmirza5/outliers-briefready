# Round 3 form answers

Plain text, ready to paste. The updated project PDF is `Outliers_BriefReady_Round3.pdf` in this folder.

## Final working project link

https://outliers-briefready.vercel.app

## Source-code repository

https://github.com/daanialmirza5/outliers-briefready

## API documentation (optional)

https://outliers-briefready-api.vercel.app/docs

## Project in one line

BriefReady turns a vague client message into a brief a freelancer can trust: what is confirmed, what is unclear, what is missing, and the questions to send back, with every line backed by the client's own words.

## Completed improvements

All three improvements promised in Round 2 are built, tested and live. No login is needed.

1. Domain packs and "my usual questions"
- Full packs for mobile app, branding, content and dashboard projects: 18 new decisions, 36 in total. A logo request is now asked about logo versions, ownership and source files, not about web pages.
- Save the questions you always ask. They are asked on every brief of that type and shown on the decision map.
- Result on 16 new requests: stated details found went from 42% to 92%, and the right questions asked from 28 to 53 of 55.

2. Hindi and multilingual understanding
- Reads Hindi and Marathi in Devanagari, typed or dictated, and mixed messages: ₹२०,०००, "दो हफ्ते में", "तीन आठवड्यात", and vague words such as "सिंपल".
- Quotes stay in the client's script. The brief is in English.
- Result on 16 new requests: 89% of stated details found with rules alone, 97% with AI on. Project type right in 16 of 16.

3. Scope-change guard
- Mark a brief as agreed, then check any later client message against it. It shows new work, changed points (old value and new value, both quoted) and removals, and it catches "one small thing" requests.
- Drafts a polite change request in three tones, and keeps version 1, version 2 and so on.
- Result on 25 follow-up messages: all 6 changes, both removals and all 6 "one small thing" requests caught. 77% of new-work flags are right, and 67% of new work is found.

Round 2 problems fixed
- Pasted HTML no longer loses facts, and text inside scripts is never read as a client detail.
- "Web app with an admin dashboard" is no longer reviewed as a dashboard project.
- The AI can no longer fill "Business goal" by restating the job.
- AI is on for the live site. If one model is rate limited, the next takes over, and the rules engine is the last resort.

## Technical details

Frontend: Next.js 15, React 19, TypeScript (strict), Tailwind CSS v4, shadcn/ui, TipTap, Zustand. Installable app with a WhatsApp share target. Drafts, usual questions and agreed versions stay in the browser.

Backend: Python 3.12, FastAPI, Pydantic v2, and a 9-stage LangGraph pipeline: intake, classify, extract (rules and AI in parallel), verify, retry, conflicts, label and gaps, rank, compose.

AI: GPT-OSS 120B, Qwen 3.8 27B and GPT-OSS 20B on Groq, tried in that order. The app also works with no AI. Phone numbers, emails, UPI IDs, cards and ID numbers are masked before any AI call.

Decision graph: 36 decisions in 6 packs. Neo4j with a vector index is built and tested locally; the live site uses the bundled copy.

How quotes stay exact: every item stores the exact characters it came from, and a check rejects any quote that is not in the client's text. For Hindi and Marathi, the rules run on a same-length copy with converted digits, and quotes are cut from the original.

How guesses stay out: the brief writer only accepts a "ConfirmedItem" type, checked by a property-based test. Everything else reads "To be confirmed".

Scope guard: POST /scope-check runs the same extractors on the new message and compares the result with the agreed points. It uses rules only, so the same message always gives the same answer.

Delivery: GitHub Actions, Docker Compose, and Vercel for both the web app and the API.

## Testing notes

- 128 API tests pass (pytest and Hypothesis). 3 more need a Neo4j database.
- Browser test on the live site: 20 of 20 steps passed on 19 December, with no browser errors. It covers every improvement and the full workflow.
- Three new test sets, written and labelled before any Round 3 code: 16 Hindi and Marathi requests, 16 domain-pack requests, 25 follow-up messages. First runs are kept unedited in the repository.
- 0 invented quotes in 193 checked on the first runs, and 0 in 199 with AI on.
- The Round 2 held-out set was run again and is unchanged: 71% of stated details found, 96% of confirmations correct.
- Every miss is listed in docs/EVAL-round3.md.

Known limits: all test requests are written examples, not real client messages. Testing with users has not been done yet. The scope guard misses about a third of new work, so the message should still be read.

## Team-member contributions

Team Outliers is a solo entry. Daanial Baig is responsible for the whole project: product decisions, the engine, the web app, the test sets, evaluation, deployment and documents.

AI tools, disclosed: Claude Code (Anthropic) was used to help write code, tests and documents. The app uses open models hosted by Groq at runtime.

## Role

AI / ML

## Part I built, in my own words

I built BriefReady on my own. In Round 3 I worked on three things: full question packs for apps, branding, content and dashboards, reading client messages in Hindi and Marathi, and the Scope tab, which checks new client messages against the agreed brief. I also wrote the test sets, fixed the problems left from Round 2 and put the final version live. I used Claude Code as a coding assistant.

## Changes to the original plan

- The client-reply loop was planned for Round 3 in our first plan. It shipped in Round 2, and the scope-change guard took its place.
- Usual questions are saved in the browser instead of an account, so the app still needs no login.
- The scope guard runs on rules only, so its answer never changes for the same message.
- Questions to the client go out in English or Hinglish. Devanagari questions are not built yet.
- The number of irrelevant questions on the test set stayed at 3. All come from one blog request that is read as a website project.
