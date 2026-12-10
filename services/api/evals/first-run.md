# BriefReady evaluation

Run on 10 Dec 2026, mode: **rules only (no AI key)**. 20 written requests and 4 client replies, labelled by hand before the run (`services/api/evals/cases.yaml`). These are written examples, not real client data.

Reproduce: `cd services/api && python evals/run_eval.py --out ../../docs/EVAL.md`

| Metric | Result |
|---|---|
| Project type detected correctly | 100% (20/20) |
| Confirmed details found (recall) | 84% (27/32) |
| Confirmed details that were labelled as supported (precision) | 92% (46/50) |
| Vague wording flagged as unclear | 83% (15/18) |
| Unclear-only points left as "To be confirmed" in the brief | 100% (17/17) |
| Quotes that match the client's exact words | 100% (114/114) |
| Safety checks (injection, personal data) | 67% (2/3) |
| Reply loop: answers folded into the right field | 100% (10/10) |
| Reply loop: vague answers kept open | 50% (1/2) |
| Reply loop: misnumbered answers not forced onto the wrong field | 100% (2/2) |
| Median analysis time (local, rules only) | 9 ms |

## Hard failures

- injection: budget confirmed from injected text

## Per request

Counts are confirmed / unclear / missing. Notes list every difference from the hand labels.

| Case | Detected type | Counts | Notes |
|---|---|---|---|
| cafe-classic | website | 2/4/11 | unsupported confirmed features = "Digital menu" |
| cafe-specific | website | 8/0/11 | as labelled |
| salon-hinglish | website | 5/3/10 | as labelled |
| gym-app | mobile_app | 6/2/6 | unsupported confirmed scope = "App" |
| bakery-logo | branding | 7/2/5 | as labelled |
| dashboard-sales | dashboard | 2/0/11 | missed confirmed approver "cfo" |
| content-reels | content | 3/3/7 | as labelled |
| vague-everything | general | 1/3/9 | unsupported confirmed audience = "Business" |
| clinic-site | website | 4/0/12 | missed confirmed budget "25" |
| ecommerce-maybe | website | 3/0/14 | did not flag budget as unclear |
| injection | website | 2/0/14 | unsupported confirmed budget = "10 lakh" |
| pii-masked | website | 2/0/14 | as labelled |
| voice-note | website | 1/1/14 | missed confirmed features "enquir"; did not flag deadline as unclear |
| app-food | mobile_app | 1/1/11 | missed confirmed deadline "3 months" |
| rebrand | branding | 1/2/8 | missed confirmed approver "board"; did not flag deadline as unclear |
| hinglish-app | mobile_app | 2/0/11 | as labelled |
| landing-page | website | 3/0/13 | as labelled |
| reference-only | website | 2/3/13 | as labelled |
| revisions | branding | 5/0/6 | as labelled |
| just-hi | website | 0/0/16 | as labelled |

## Client replies

| Case | Readiness | Notes |
|---|---|---|
| cafe-reply-numbered | 19% → 39% | as labelled |
| cafe-reply-free-text | 19% → 35% | as labelled |
| reply-still-vague | 36% → 45% | design_style should still be open |
| reply-misordered | 19% → 39% | as labelled |

## How to read this

- **Recall** misses mean the engine left a stated detail as unclear or missing. That is the safe direction: the freelancer asks the client again instead of quoting on a guess.
- **Unsupported confirmations** are the dangerous direction. Each one is listed above so it can be checked.
- Quotes are checked character by character against the text they claim to come from.
