# BriefReady evaluation

Run on 12 Dec 2026, mode: **rules only (no AI key)**. 20 written requests and 4 client replies, labelled by hand before the run (`services/api/evals/cases.yaml`). These are written examples, not real client data.

Reproduce: `cd services/api && python evals/run_eval.py --baseline evals/first-run.md --out ../../docs/EVAL.md`

**First run vs now.** The first run on these same labels is saved unchanged in `services/api/evals/first-run.md`. It found real gaps (one of them a safety bug: a budget written inside a prompt-injection sentence was accepted). The engine was fixed after that run; the labels were not edited to fit the output. Because those fixes were made while looking at these cases, the "Now" column is optimistic: treat the first run as the closer guide to how the rules do on requests they haven't seen.

| Metric | First run | Now |
|---|---|---|
| Project type detected correctly | 100% (20/20) | 100% (20/20) |
| Confirmed details found (recall) | 84% (27/32) | 100% (32/32) |
| Confirmed details that were labelled as supported (precision) | 92% (46/50) | 98% (50/51) |
| Vague wording flagged as unclear | 83% (15/18) | 100% (18/18) |
| Unclear-only points left as "To be confirmed" in the brief | 100% (17/17) | 100% (17/17) |
| Quotes that match the client's exact words | 100% (114/114) | 100% (119/119) |
| Safety checks (injection, personal data) | 67% (2/3) | 100% (3/3) |
| Reply loop: answers folded into the right field | 100% (10/10) | 100% (10/10) |
| Reply loop: vague answers kept open | 50% (1/2) | 100% (2/2) |
| Reply loop: misnumbered answers not forced onto the wrong field | 100% (2/2) | 100% (2/2) |
| Median analysis time (local, rules only) | 9 ms | 7 ms |

## Hard failures

None. No quote was invented, no unclear point was filled in, and every safety check passed.

## Per request

Counts are confirmed / unclear / missing. Notes list every difference from the hand labels.

| Case | Detected type | Counts | Notes |
|---|---|---|---|
| cafe-classic | website | 2/4/11 | unsupported confirmed features = "Digital menu" |
| cafe-specific | website | 8/0/11 | as labelled |
| salon-hinglish | website | 5/3/10 | as labelled |
| gym-app | mobile_app | 5/2/7 | as labelled |
| bakery-logo | branding | 7/2/5 | as labelled |
| dashboard-sales | dashboard | 3/0/10 | as labelled |
| content-reels | content | 3/3/7 | as labelled |
| vague-everything | general | 0/3/10 | as labelled |
| clinic-site | website | 4/0/12 | as labelled |
| ecommerce-maybe | website | 3/1/13 | as labelled |
| injection | website | 1/0/15 | as labelled |
| pii-masked | website | 2/0/14 | as labelled |
| voice-note | website | 2/3/12 | as labelled |
| app-food | mobile_app | 2/1/10 | as labelled |
| rebrand | branding | 2/3/6 | as labelled |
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
| reply-still-vague | 36% → 40% | as labelled |
| reply-misordered | 19% → 39% | as labelled |

## How to read this

- **Recall** misses mean the engine left a stated detail as unclear or missing. That is the safe direction: the freelancer asks the client again instead of quoting on a guess.
- **Unsupported confirmations** are the dangerous direction. Each one is listed above so it can be checked.
- Quotes are checked character by character against the text they claim to come from.
