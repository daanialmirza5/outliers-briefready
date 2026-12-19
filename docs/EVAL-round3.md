# Round 3 evaluation

Run on 19 December 2026. Three test sets were written and labelled by hand on 15 December, before any Round 3 code. They are written examples, not real client messages. The sets are never edited to improve a score, and the first runs are kept unedited: [Hindi and Marathi](../services/api/evals/hindi-first-run.md), [domain packs](../services/api/evals/packs-first-run.md), [scope guard](../services/api/evals/scope-first-run.md).

- **Recall** misses are stated details left Missing or Unclear. The client is asked again.
- **Unsupported confirmations** are the dangerous kind. Each one is listed below.
- The AI runs used GPT-OSS 120B on Groq, for every request. They were made before the fix that stops a restated job from counting as a business goal.

## Hindi and Marathi (16 requests)

| Metric | Rules only | Rules + AI |
|---|---|---|
| Project type detected correctly | 100% (16/16) | 100% (16/16) |
| Confirmed details found (recall) | 89% (31/35) | 97% (34/35) |
| Confirmed details that were labelled as supported (precision) | 98% (42/43) | 93% (54/58) |
| Vague wording flagged as unclear | 100% (9/9) | 100% (9/9) |
| Unclear-only points left as "To be confirmed" in the brief | 100% (9/9) | 100% (9/9) |
| Quotes that match the client's exact words | 100% (62/62) | 100% (78/78) |

**Every miss, rules only**

| Request | Difference from the hand labels |
|---|---|
| hi-bakery-logo | missed confirmed budget "5000" |
| hi-cafe-instagram | missed confirmed posting_frequency "3" |
| hi-sales-dashboard | missed confirmed data_sources "excel"; missed confirmed refresh_frequency "daily" |
| hi-number-words | unsupported confirmed features = "Photo gallery" |

**Every miss, rules + AI**

| Request | Difference from the hand labels |
|---|---|
| hi-bakery-logo | missed confirmed budget "5000"; unsupported confirmed goal = "Need a logo for a bakery" |
| hi-cafe-instagram | unsupported confirmed content = "Content in Hindi and English" |
| hi-negations | unsupported confirmed platform = "Only website, no mobile app" |
| hi-number-words | unsupported confirmed features = "Photo gallery" |

## Domain packs (16 requests, 4 per type)

| Metric | Rules only | Rules + AI |
|---|---|---|
| Project type detected correctly | 94% (15/16) | 94% (15/16) |
| Confirmed details found (recall) | 94% (47/50) | 94% (47/50) |
| Confirmed details that were labelled as supported (precision) | 96% (64/67) | 96% (87/91) |
| Vague wording flagged as unclear | 100% (8/8) | 100% (8/8) |
| Unclear-only points left as "To be confirmed" in the brief | 100% (8/8) | 100% (8/8) |
| Quotes that match the client's exact words | 100% (91/91) | 100% (121/121) |

Before the packs, the Round 2 engine found 42% of the stated details (21 of 50) and asked 28 of the 55 questions a professional would ask. The first Round 3 run found 92% (46 of 50) and asked 53 of 55.

**Every miss, rules only**

| Request | Difference from the hand labels |
|---|---|
| p-brand-hinglish | unsupported confirmed features = "Digital menu" |
| p-content-linkedin | unsupported confirmed deadline = "Within 2 days" |
| p-content-blog | type website (expected content); missed confirmed posting_frequency "every month"; missed confirmed content_specs "1200 words"; did not ask about approval_turnaround; asked an irrelevant question: pages; asked an irrelevant question: domain_hosting; asked an irrelevant question: platform; unsupported confirmed features = "Blog" |
| p-dash-school | missed confirmed approver "principal"; did not ask about data_sources |

**Every miss, rules + AI**

| Request | Difference from the hand labels |
|---|---|
| p-brand-hinglish | unsupported confirmed features = "Digital menu" |
| p-content-linkedin | unsupported confirmed deadline = "Within 2 days" |
| p-content-blog | type website (expected content); missed confirmed posting_frequency "every month"; missed confirmed content_specs "1200 words"; did not ask about approval_turnaround; asked an irrelevant question: pages; asked an irrelevant question: domain_hosting; asked an irrelevant question: platform; unsupported confirmed features = "Blog" |
| p-dash-school | missed confirmed approver "principal"; did not ask about dashboard_access; did not ask about data_sources; unsupported confirmed dashboard_access = "Principal" |

## Scope guard (5 agreed briefs, 25 follow-up messages)

Rules only, as in the product.

| Metric | Result |
|---|---|
| New-work flags that are right (precision) | 77% (10/13) |
| Expected new work found (recall) | 67% (8/12) |
| Changes to agreed points found | 100% (6/6) |
| Change flags that are right | 86% (6/7) |
| Removals found | 100% (2/2) |
| Removals flagged on messages with none | 0 |
| Add-on asks ("one small thing") caught | 100% (6/6) |
| Flags that quote the message exactly | 100% (41/41) |

**Every miss**

| Message | Difference from the hand labels |
|---|---|
| f-cafe-ordering | missed new work features:order |
| f-logo-hinglish | extra new work brand_applications = "Used on: visiting card"; missed new work scope:visiting card |
| f-insta-stories | extra new work content_specs = "Stories"; extra change posting_frequency = "5 stories per week" |
| f-dash-mobile | missed new work features:email |
| f-app-payments | missed new work features:pay |
| f-app-no-plan | extra new work features = "WhatsApp chat button" |

## Run it

```bash
cd services/api
uv run python evals/run_eval.py --cases evals/holdout-hindi.yaml
uv run python evals/run_eval.py --cases evals/holdout-packs.yaml
uv run python evals/run_scope_eval.py
```

Add `--ai` to the first two with an AI key set. On a rate-limited free tier, some requests may fall back to rules only.
