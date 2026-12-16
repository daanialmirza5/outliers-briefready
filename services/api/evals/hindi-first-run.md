# Hindi / Marathi held-out set: first run (17 Dec 2026, rules only, no AI)

This is the untouched first run on `evals/holdout-hindi.yaml`. The set was written by hand on
15 Dec 2026, before any Round 3 code, and must never be used to tune the rules.

Notes on the four misses, written after looking at them (the set itself is not edited):
- `posting_frequency`, `data_sources`, `refresh_frequency` are decisions of the new domain packs
  (Round 3 improvement 1), which did not exist yet at this run.
- `hi-bakery-logo` budget: the engine found it ("₹5,000", quoted as "५००० रुपये"); the label
  expected the substring "5000", which neither the formatted value nor the Devanagari quote contains.
  A label-format mismatch, counted as a miss here anyway.

Before Round 3 (15 Dec, same engine without the Devanagari work) the sample request
"मुझे अपनी दुकान के लिए वेबसाइट चाहिए, बजट ₹२०,०००, दो हफ्ते में…" was classified "general"
with 1 fact found.

---
# BriefReady evaluation

Run on 17 Dec 2026, mode: **rules only (no AI key)**. 16 written requests and 0 client replies, labelled by hand before the run (`services/api/evals/holdout-hindi.yaml`). These are written examples, not real client data.

Reproduce: `cd services/api && python evals/run_eval.py --cases 'evals\holdout-hindi.yaml' --out 'evals\hindi-first-run.md'`

| Metric | Result |
|---|---|
| Project type detected correctly | 100% (16/16) |
| Confirmed details found (recall) | 89% (31/35) |
| Confirmed details that were labelled as supported (precision) | 98% (42/43) |
| Vague wording flagged as unclear | 100% (9/9) |
| Unclear-only points left as "To be confirmed" in the brief | 100% (9/9) |
| Quotes that match the client's exact words | 100% (62/62) |
| Safety checks (injection, personal data) | n/a |
| Reply loop: answers folded into the right field | n/a |
| Reply loop: vague answers kept open | n/a |
| Reply loop: misnumbered answers not forced onto the wrong field | n/a |
| Median analysis time (local, rules only) | 13 ms |

## Hard failures

None. No quote was invented, no unclear point was filled in, and every safety check passed.

## Per request

Counts are confirmed / unclear / missing. Notes list every difference from the hand labels.

| Case | Detected type | Counts | Notes |
|---|---|---|---|
| hi-clothes-shop | website | 4/0/12 | as labelled |
| hi-coaching-centre | website | 3/1/12 | as labelled |
| hi-restaurant-diwali | website | 4/1/12 | as labelled |
| hi-salon-app | mobile_app | 4/0/9 | as labelled |
| hi-bakery-logo | branding | 3/1/8 | missed confirmed budget "5000" |
| hi-cafe-instagram | content | 5/0/8 | missed confirmed posting_frequency "3" |
| hi-sales-dashboard | dashboard | 0/0/13 | missed confirmed data_sources "excel"; missed confirmed refresh_frequency "daily" |
| mr-bakery-site | website | 5/0/12 | as labelled |
| mr-clinic-site | website | 3/1/12 | as labelled |
| mix-yoga-landing | website | 3/1/12 | as labelled |
| hi-all-vague | website | 0/3/13 | as labelled |
| hi-jewellery-store | website | 5/0/14 | as labelled |
| hi-hedged-blog | website | 2/2/13 | as labelled |
| hi-approver-content | website | 3/0/13 | as labelled |
| hi-negations | website | 3/0/15 | as labelled |
| hi-number-words | website | 5/0/12 | unsupported confirmed features = "Photo gallery" |

## Client replies

| Case | Readiness | Notes |
|---|---|---|

## How to read this

- **Recall** misses mean the engine left a stated detail as unclear or missing. That is the safe direction: the freelancer asks the client again instead of quoting on a guess.
- **Unsupported confirmations** are the dangerous direction. Each one is listed above so it can be checked.
- Quotes are checked character by character against the text they claim to come from.
