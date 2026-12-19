# Round 3 form answers

In the order of the form. Plain text, ready to paste.

## Hackathon name

TryHackingMe Hackathon

## Team name

Outliers

## Team leader: full name

Daanial Baig

## Team leader: email

(The same email as in Rounds 1 and 2.)

## Team members' names

Daanial Baig

## Final working project link

https://outliers-briefready.vercel.app

## Final source-code repository

https://github.com/daanialmirza5/outliers-briefready

## Google Drive link to the final product PDF

(Upload `Outliers_BriefReady_Round3.pdf` from this folder. Share it as "Anyone with the link", Viewer. Paste the link.)

## Complete list of features

Paste a client message and get a brief, a checklist and questions. No login.
Dictate a message in English, Hindi or Marathi
Import a WhatsApp chat export, an email, a Word file or a PDF, and keep only the client's messages
Install the app on Android and share a message to it from WhatsApp
Understand English, Hinglish, Hindi and Marathi, also mixed in one message
Label every point Confirmed, Unclear or Missing, with the client's exact words quoted
Detect the project type: website, mobile app, branding, content, dashboard or general. Switch it in one click.
Explain vague words such as "modern" or "सिंपल" with "could mean" options
Show contradictions side by side, such as two budgets, and keep them out of the brief until one is chosen
Warn when the budget looks small for the work
Edit, relabel or remove any finding, or fill a gap with "I know this"
Editable brief, where every unknown reads "To be confirmed"
Editable deliverables checklist
Up to seven client questions, ranked by what blocks the quote, in Friendly, Formal or Hinglish
"My usual questions": save a question once, and it is asked on every brief of that type
A tap-to-answer link that the client opens on a phone
Paste the client's reply, and the brief updates with quotes from the reply
Decision map: what the project needs, what depends on what, and which milestones are blocked
Mark a brief as agreed, then check later messages for new work, changes and removals
Draft a polite change request in three tones, and keep version 1, version 2 and so on
Copy as Markdown or plain text, download, print to PDF, or share a read-only link
Last 10 drafts kept in the browser, with nothing stored on a server
Dark mode, keyboard access, command palette (Ctrl+K) and a phone layout
Phone numbers, emails, UPI IDs, cards and ID numbers masked before any AI call
Instructions hidden in a client message ("ignore previous instructions") are flagged and not followed
Three AI models with automatic hand-over. If all are busy, the rules engine writes the full brief.
Public API with documentation: https://outliers-briefready-api.vercel.app/docs

## Technical architecture and implementation summary

COMPONENTS
Web app: Next.js 15, React 19, TypeScript (strict), Tailwind CSS v4, shadcn/ui, TipTap, Zustand. Drafts, usual questions and agreed versions stay in the browser.
Engine: Python 3.12, FastAPI, Pydantic v2 and LangGraph.
Knowledge: a decision graph with 36 decisions in 6 project packs. Neo4j with a vector index is built and tested locally. The live site uses a bundled copy of the same graph.

DATA FLOW
Browser, then the web app's own API routes (size limits and a timeout), then the engine. The engine has 9 stages: intake (mask personal details), classify, extract (rules and AI in parallel), verify every quote, retry AI once, find conflicts, label and find gaps, rank, compose. Nothing is stored on the server.

MODELS AND APIS
GPT-OSS 120B, Qwen 3.8 27B and GPT-OSS 20B on Groq, tried in that order. If one is rate limited, the next takes over. If all are, the rules engine produces the full brief. Main endpoints: POST /analyze and POST /scope-check.

INFRASTRUCTURE
Web and API on Vercel. Docker Compose for local use. GitHub Actions runs lint, tests, test-set checks and builds on every push.

HOW GUESSES STAY OUT
Every item stores the exact characters it came from. A check rejects any quote that is not in the client's text. The brief writer only accepts a "ConfirmedItem" type, so an unclear value cannot reach the brief. A property-based test checks this.

THE HARDEST PROBLEM
Keeping quotes exact in two scripts. The engine must calculate with 20,000 while the quote still reads ₹२०,०००. Translating first would have broken every quote position. Devanagari digits map one to one onto 0-9, so the rules read a copy of the text with the same length, and each quote is cut from the original at the same place. Standard word boundaries also split Hindi words at vowel signs, so the Hindi rules use their own. Result: 62 of 62 Hindi and Marathi quotes are exact.

## Testing details

WHAT WAS TESTED, AND HOW
Unit and integration: 130 API tests pass (pytest and Hypothesis). 3 more need a Neo4j database.
Browser, full workflow: 20 of 20 steps passed on the live site on 19 December, with no browser errors. It covers all three improvements, the client reply, both links, chat import and mobile.
Browser, errors and misuse: 17 of 17 checks passed on the live site on 19 December. Empty and blank input, emoji, random text, very long messages, double submit, refresh during a review, the same action twice, broken links, server unreachable, a request lost on the network, wrong file type, browser back.
Accuracy: three new test sets, written and labelled before any Round 3 code. First runs are kept unedited in the repository.
- Hindi and Marathi, 16 requests: 89% of stated details found with rules alone, 97% with AI on.
- Project packs, 16 requests: 42% before, 92% on the first run, 94% now.
- Scope guard, 25 follow-up messages: all 6 changes, both removals and all 6 "one small thing" requests caught.
- Invented quotes: 0 of 193 on the first runs, 0 of 199 with AI on.

WHAT WE FOUND AND FIXED
- Pasted email HTML lost facts, and a number inside a script could be read as the budget. Now only the visible text is read.
- The AI could restate the job as the "Business goal", which hid an important question. This is now rejected.
- "Web app with an admin dashboard" was reviewed as a dashboard project. Fixed.
- The same usual question could be saved twice. Fixed.
- A message like "hi" gave a long list of gaps with no advice. It now says what to do next.
- A request lost on a poor connection left the page waiting forever. It is now sent again after 9 seconds.
- A slow AI provider could end in an error page. All AI models now share a 12-second limit, then the rules engine writes the brief.

STILL IMPERFECT
- No testing with real users yet. All test messages are written examples.
- The scope guard finds 67% of new work, and 77% of its new-work flags are right. Read the message too.
- "A blog every month" is read as a website project, which causes 3 irrelevant questions. The type can be switched in one click.
- The free AI tier has a daily limit. After that, the rules engine writes the brief.
Every miss is listed in docs/EVAL-round3.md.

## Improvement 1: what you committed to, and what you delivered

COMMITTED IN ROUND 2: Domain packs and "my usual questions". Full packs for mobile app, branding, content and dashboard, each with its own decisions, dependencies, milestones and questions in three tones. Users can save their own questions, which are ranked with the rest, asked on every brief of that type and shown on the map.

DELIVERED: All of it, live. The four packs add 18 decisions, so there are now 36 in 6 packs. A logo request is asked about logo versions, colours, ownership and source files, not about pages and hosting. "My usual questions" is in the Questions tab. Saved questions are ranked, asked every time, shown on the map as "(yours)" and included in the client's answer link. They are saved in the browser, so no login is needed.

MEASURED on 16 new requests: stated details found went from 42% to 92% on the first run (94% now). Questions a professional would ask went from 28 to 53 of 55. Irrelevant questions did not go down: 3 before and 3 now, all from one request.

TRY IT: paste "Need a logo for my tea stall called Chai Adda. Budget 5k." and open Questions.

## Improvement 2: what you committed to, and what you delivered

COMMITTED IN ROUND 2: Hindi and multilingual understanding. Devanagari numbers and money, dates and durations, a Hindi list of vague words, then Marathi. Quotes stay in the client's script, and the brief is in clear English.

DELIVERED: All of it, live. BriefReady reads Hindi and Marathi, typed or dictated, and messages that mix scripts. ₹२०,००० becomes ₹20,000, "दो हफ्ते में" becomes "Within 2 weeks", and "सिंपल" is marked unclear. It also handles festivals, pages, features, "no" and "maybe". Quotes stay in Devanagari. Questions to the client go out in English or Hinglish; Devanagari questions were not part of this commitment and are on the roadmap.

MEASURED on 16 new requests: 89% of stated details found with rules alone, 97% with AI on. Project type right in 16 of 16. All quotes exact.

TRY IT: paste "मुझे अपनी कपड़ों की दुकान के लिए वेबसाइट चाहिए। बजट ₹१८,००० है, तीन हफ्ते में चाहिए।"

## Improvement 3: what you committed to, and what you delivered

COMMITTED IN ROUND 2: Scope-change guard. Mark a brief as agreed, and check every later client message against it. Flag new work with the client's quote, show changes as old value and new value with both quoted, and draft a polite change request.

DELIVERED: All of it, live in the Scope tab. It shows new work, changes, removals and what was already agreed, and it catches "one small thing" requests. The change request comes in three tones and leaves the extra cost and days for you to fill in. When the client agrees, the brief becomes version 2 and the history is kept. It uses rules only, so the same message always gives the same answer.

MEASURED on 25 follow-up messages: all 6 changes, both removals and all 6 "one small thing" requests caught. 77% of new-work flags are right, and 67% of new work is found.

TRY IT: choose New request and paste "Website for my cafe: home, menu, gallery and contact pages. Budget Rs 25,000, live by 15 January." Open Scope, mark it as agreed, then check "One small thing, can you also add a blog? We need it by 5 January now."

## Anything else you improved after Round 2

- AI is now on for the live site, with three models and automatic hand-over. In Round 2 the live site ran on rules only.
- Pasted HTML is read correctly.
- A business goal must be a real goal, not the job repeated.
- The main thing the client asks for now decides the project type.
- Marathi dictation.
- A hint when a message has no project details, and a helpful page for unknown addresses.
- Lost requests are sent again, and all AI models share one time limit, so a review does not hang.
- A second browser test for errors and misuse, and all new test sets in GitHub Actions.
- README with steps for macOS, Linux and Windows.

## Product roadmap and future development plan

The order follows our two weakest points: no user testing yet, and a scope guard that finds 67% of new work.

1. JANUARY 2027: PROVE IT WITH REAL USERS
For: freelancers who get jobs on WhatsApp.
What: sessions with 5 working freelancers on their own client messages, and a new test set from messages they agree to share, anonymised.
Takes: recruiting and about an hour each. The plan is ready in docs/USER-TESTING.md.
Done when: the results and the first-run scores on real messages are published.

2. FEBRUARY 2027: CATCH MORE EXTRA WORK
For: freelancers with an agreed job.
What: AI suggests new work that the rules miss, marked "check this", behind the same quote check.
Takes: one new extractor and 40 new follow-up messages, labelled first.
Done when: 85% of new work is found, with flags at least as accurate as today (77%).

3. MARCH 2027: ANSWER IN THE CLIENT'S LANGUAGE
For: clients who do not write in English.
What: questions, the answer page and change requests in Hindi and Marathi script. Then Gujarati, reading only.
Takes: question texts for 36 decisions in two languages, checked by native speakers.
Done when: a Hindi speaker can finish the answer page without help.

4. APRIL 2027: FROM BRIEF TO QUOTE
For: freelancers who write quotes by hand.
What: a quote page built from the agreed checklist, with the freelancer's own rates and GST. Accepted scope changes become extra lines.
Takes: a rate card in the browser and a print layout. Prices come from the user, never from AI.
Done when: a quote can be sent without opening another app.

5. AFTER THAT, ONLY IF USERS ASK: SMALL TEAMS
For: agencies of 2 to 10 people.
What: optional accounts with shared packs, questions on every device and a history for each client. The app without a login stays.
Takes: login, a hosted database, backups, a privacy policy and a paid AI tier.
Starts if: at least 3 teams ask for it in step 1.

Alongside: a paid AI tier when daily use reaches the free limit, masking of personal names before AI calls, and a fix for the blog request that is read as a website.

## Before ticking the boxes

1. Push the code. The repository must show the "docs: Round 3" commits.
2. Open the project link, the repository and the Drive link in a private window.
3. Tick the boxes and submit once, as the team leader.
