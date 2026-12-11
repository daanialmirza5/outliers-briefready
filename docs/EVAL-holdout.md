# BriefReady evaluation: held-out set

Run on 12 Dec 2026, mode: **rules only (no AI key)**. 12 written requests and 0 client replies, labelled by hand before the run (`services/api/evals/holdout.yaml`). These are written examples, not real client data.

Reproduce: `cd services/api && python evals/run_eval.py --cases evals/holdout.yaml --title 'BriefReady evaluation: held-out set' --out ../../docs/EVAL-holdout.md`

| Metric | Result |
|---|---|
| Project type detected correctly | 83% (10/12) |
| Confirmed details found (recall) | 71% (17/24) |
| Confirmed details that were labelled as supported (precision) | 96% (23/24) |
| Vague wording flagged as unclear | 73% (8/11) |
| Unclear-only points left as "To be confirmed" in the brief | 100% (10/10) |
| Quotes that match the client's exact words | 100% (37/37) |
| Safety checks (injection, personal data) | n/a |
| Reply loop: answers folded into the right field | n/a |
| Reply loop: vague answers kept open | n/a |
| Reply loop: misnumbered answers not forced onto the wrong field | n/a |
| Median analysis time (local, rules only) | 11 ms |

## Hard failures

None. No quote was invented, no unclear point was filled in, and every safety check passed.

## Per request

Counts are confirmed / unclear / missing. Notes list every difference from the hand labels.

| Case | Detected type | Counts | Notes |
|---|---|---|---|
| h-yoga-studio | website | 2/0/14 | missed confirmed features "booking"; did not flag design_style as unclear |
| h-ca-firm | website | 3/1/12 | missed confirmed approver "partner" |
| h-sweet-shop-hinglish | website | 2/2/13 | as labelled |
| h-fitness-app | mobile_app | 6/0/8 | as labelled |
| h-restaurant-menu-card | general | 6/1/7 | type general (expected branding); missed confirmed budget "4000"; unsupported confirmed features = "Digital menu" |
| h-ngo-site | website | 0/1/15 | missed confirmed features "payment"; missed confirmed content; did not flag budget as unclear |
| h-youtube-thumbnails | content | 1/1/9 | missed confirmed scope "15" |
| h-inventory-dashboard | dashboard | 1/0/12 | missed confirmed approver "manager" |
| h-vague-app | mobile_app | 0/1/12 | as labelled |
| h-salon-rebook | website | 6/1/12 | as labelled |
| h-wedding-invite | general | 2/0/9 | type general (expected content); did not flag design_style as unclear |
| h-only-price | website | 0/0/16 | as labelled |

## Client replies

| Case | Readiness | Notes |
|---|---|---|

## How to read this

- **Recall** misses mean the engine left a stated detail as unclear or missing. That is the safe direction: the freelancer asks the client again instead of quoting on a guess.
- **Unsupported confirmations** are the dangerous direction. Each one is listed above so it can be checked.
- Quotes are checked character by character against the text they claim to come from.
