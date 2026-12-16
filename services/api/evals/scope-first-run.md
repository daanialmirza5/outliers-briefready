# Scope-change guard: labelled follow-up messages

Run on 17 Dec 2026, rules only. 5 agreed briefs, 25 follow-up messages (`services/api/evals/scope-followups.yaml`), written examples labelled by hand before the first run.

| Metric | Result |
|---|---|
| New-work flags that are right (precision) | 71% (10/14) |
| Expected new work found (recall) | 67% (8/12) |
| Changes to agreed points found | 100% (6/6) |
| Change flags that are right | 86% (6/7) |
| Removals found | 100% (2/2) |
| Removals flagged on messages with none | 0 |
| Add-on asks ("one small thing") caught | 100% (6/6) |
| Flags that quote the message exactly | 100% (41/41) |

## Per message

| Message | Flags | Notes | Time |
|---|---|---|---|
| f-cafe-blog | new_work:features, unclear_ask:- | as labelled | 2 ms |
| f-cafe-ordering | new_work:features | missed new work features:order | 1 ms |
| f-cafe-deadline | change:deadline, unclear_ask:- | as labelled | 1 ms |
| f-cafe-thanks | in_scope:pages, in_scope:features, in_scope:features, in_scope:features | as labelled | 1 ms |
| f-cafe-drop-gallery | removal:pages | as labelled | 1 ms |
| f-logo-cups | new_work:brand_applications, unclear_ask:- | as labelled | 1 ms |
| f-logo-ai-file | new_work:deliverables_format, new_work:deliverables_format, in_scope:deliverables_format, in_scope:deliverables_format | as labelled | 1 ms |
| f-logo-revisions | change:revisions | as labelled | 1 ms |
| f-logo-ok | no flags | as labelled | 1 ms |
| f-logo-hinglish | new_work:brand_applications, unclear_ask:- | extra new work brand_applications = "Used on: visiting card"; missed new work scope:visiting card | 1 ms |
| f-insta-daily | change:posting_frequency, in_scope:posting_frequency | as labelled | 3 ms |
| f-insta-facebook | new_work:channels, new_work:channels | as labelled | 1 ms |
| f-insta-stories | change:posting_frequency, new_work:scope, new_work:content_specs, unclear_ask:- | extra new work content_specs = "Stories"; extra change posting_frequency = "5 stories per week" | 2 ms |
| f-insta-photos | no flags | as labelled | 1 ms |
| f-insta-budget-down | change:budget | as labelled | 1 ms |
| f-dash-daily | change:refresh_frequency | as labelled | 1 ms |
| f-dash-tally | new_work:data_sources, in_scope:data_sources, unclear_ask:- | as labelled | 1 ms |
| f-dash-mobile | unclear_ask:- | missed new work features:email | 1 ms |
| f-dash-question | new_work:data_sources | extra new work data_sources = "Excel" | 1 ms |
| f-dash-hindi | unclear_ask:- | as labelled | 2 ms |
| f-app-ios | new_work:platform | as labelled | 1 ms |
| f-app-payments | no flags | missed new work features:pay | 1 ms |
| f-app-sooner | change:deadline | as labelled | 1 ms |
| f-app-no-plan | new_work:features, in_scope:features, removal:scope | extra new work features = "WhatsApp chat button" | 1 ms |
| f-app-thanks | in_scope:features | as labelled | 2 ms |
