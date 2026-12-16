"""The client's answer form: every question offers choices, and picking them settles the point.

The form sends back "1. <choice>" lines, exactly what the reply loop reads.
"""

from briefready.gaps import decision_status
from briefready.models import Label, QuestionRef
from briefready.pipeline import analyze
from briefready.reply import apply_reply

REQ = ("Hi, I need a modern website for my cafe. Should look premium but simple. We want online ordering maybe, "
       "and it should be ready quickly. Budget is flexible but not too high.")


def form_reply(r) -> str:
    lines = []
    for n, q in enumerate(r.questions, 1):
        pick = ", ".join(q.options[:2]) if q.multi else q.options[0]
        lines.append(f"{n}. {pick}")
    return "\n".join(lines)


def test_every_question_offers_choices(graph):
    for text in [REQ, "Need a logo for my bakery", "Build an app for my gym", "I want a sales dashboard in Power BI"]:
        r = analyze(text, graph=graph)
        for q in r.questions:
            if q.field in {"audience", "references", "scope", "brand_name"}:
                continue  # free-text answers (a brand's exact name cannot be picked from a list)
            assert q.options, (text, q.field)


def test_picking_the_offered_choices_settles_every_question(graph):
    r = analyze(REQ, graph=graph)
    refs = [QuestionRef(field=q.field, quote=q.quote, text=q.text["friendly"]) for q in r.questions]
    reply = form_reply(r)
    r2 = apply_reply(REQ, r.meta.project_type, r.items, [], reply, refs, graph=graph)
    status = decision_status([i for i in r2.items if i.label is not Label.MISSING])
    asked = [q.field for q in r.questions if q.field not in {"audience", "references", "scope"}]
    assert all(status.get(f) is Label.CONFIRMED for f in asked), {f: status.get(f) for f in asked}
    assert r2.counts.readiness > r.counts.readiness + 30
