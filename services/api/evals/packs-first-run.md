# Domain packs held-out set: first run (17 Dec 2026, rules only, no AI)

This is the untouched first run on `evals/holdout-packs.yaml` (16 requests, 4 per project type),
written by hand on 15 Dec 2026 before any Round 3 code and never used to tune the rules.

Before / after, same set, rules only. "Before" is the engine at commit 3262dc4, without the packs.

| Type | Details found, before → after | Should-ask covered, before → after | Irrelevant questions, before → after |
|---|---|---|---|
| Mobile app | 8/11 → 11/11 | 7/14 → 14/14 | 0 → 0 |
| Branding | 6/14 → 13/14 | 8/15 → 15/15 | 0 → 0 |
| Content | 3/12 → 10/12 | 6/13 → 12/13 | 3 → 3 |
| Dashboard | 4/13 → 12/13 | 7/13 → 12/13 | 0 → 0 |
| **All** | **21/50 (42%) → 46/50 (92%)** | **28/55 → 53/55** | **3 → 3** |

The 3 irrelevant questions all come from one request (`p-content-blog`, "SEO blog articles for my travel
agency website"), which is classified as a website, so it gets the website pack.

---
# BriefReady evaluation

Run on 17 Dec 2026, mode: **rules only (no AI key)**. 16 written requests and 0 client replies, labelled by hand before the run (`services/api/evals/holdout-packs.yaml`). These are written examples, not real client data.

Reproduce: `cd services/api && python evals/run_eval.py --cases 'evals\holdout-packs.yaml' --out 'evals\packs-first-run.md'`

| Metric | Result |
|---|---|
| Project type detected correctly | 94% (15/16) |
| Confirmed details found (recall) | 92% (46/50) |
| Confirmed details that were labelled as supported (precision) | 95% (63/66) |
| Vague wording flagged as unclear | 100% (8/8) |
| Unclear-only points left as "To be confirmed" in the brief | 100% (8/8) |
| Quotes that match the client's exact words | 100% (90/90) |
| Safety checks (injection, personal data) | n/a |
| Reply loop: answers folded into the right field | n/a |
| Reply loop: vague answers kept open | n/a |
| Reply loop: misnumbered answers not forced onto the wrong field | n/a |
| Median analysis time (local, rules only) | 11 ms |

## Per project type (domain packs)

Should-ask: a professional would still ask these; they must come out as Missing or Unclear. Irrelevant: decisions that must not be raised as Missing for this kind of project.

| Type | Confirmed details found | Should-ask covered | Irrelevant questions |
|---|---|---|---|
| branding | 13/14 | 15/15 | 0 |
| content | 10/12 | 12/13 | 3 |
| dashboard | 12/13 | 12/13 | 0 |
| mobile_app | 11/11 | 14/14 | 0 |

## Hard failures

None. No quote was invented, no unclear point was filled in, and every safety check passed.

## Per request

Counts are confirmed / unclear / missing. Notes list every difference from the hand labels.

| Case | Detected type | Counts | Notes |
|---|---|---|---|
| p-app-tiffin | mobile_app | 7/0/10 | as labelled |
| p-app-society | mobile_app | 3/1/12 | as labelled |
| p-app-gym-vague | mobile_app | 3/2/12 | as labelled |
| p-app-hinglish | mobile_app | 4/0/13 | as labelled |
| p-brand-bakery | branding | 4/1/10 | missed confirmed brand_applications "cups" |
| p-brand-startup | branding | 7/0/10 | as labelled |
| p-brand-signboard | branding | 4/1/10 | as labelled |
| p-brand-hinglish | branding | 6/0/10 | unsupported confirmed features = "Digital menu" |
| p-content-cafe | content | 10/0/8 | as labelled |
| p-content-linkedin | content | 7/0/9 | unsupported confirmed deadline = "Within 2 days" |
| p-content-blog | website | 4/2/11 | type website (expected content); missed confirmed posting_frequency "every month"; missed confirmed content_specs "1200 words"; did not ask about approval_turnaround; asked an irrelevant question: pages; asked an irrelevant question: domain_hosting; asked an irrelevant question: platform; unsupported confirmed features = "Blog" |
| p-content-vague | content | 0/2/13 | as labelled |
| p-dash-sales | dashboard | 9/0/9 | as labelled |
| p-dash-school | dashboard | 7/0/7 | missed confirmed approver "principal"; did not ask about data_sources |
| p-dash-realtime | dashboard | 4/1/10 | as labelled |
| p-dash-vague | dashboard | 1/0/13 | as labelled |

## Client replies

| Case | Readiness | Notes |
|---|---|---|

## How to read this

- **Recall** misses mean the engine left a stated detail as unclear or missing. That is the safe direction: the freelancer asks the client again instead of quoting on a guess.
- **Unsupported confirmations** are the dangerous direction. Each one is listed above so it can be checked.
- Quotes are checked character by character against the text they claim to come from.
