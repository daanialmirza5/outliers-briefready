"""Question ranking (stage 7).

score = impact x uncertainty + 0.05 x (number of decisions that depend on this one)
Missing decisions are fully uncertain (1.0); unclear ones are partly known (0.7).
Only the top 7 questions are kept, so the client gets a short, useful message.
"""

from __future__ import annotations

from .gaps import decision_status
from .graph import DecisionGraph
from .models import Item, Label, Question

MAX_QUESTIONS = 7
UNCERTAINTY = {Label.MISSING: 1.0, Label.UNCLEAR: 0.7}

_PREFIX = {
    "friendly": 'You mentioned "{q}". ',
    "formal": 'Regarding "{q}": ',
    "hinglish": 'Aapne "{q}" likha hai. ',
}
_OPTIONS = {
    "friendly": " For example: {o}.",
    "formal": " For example: {o}.",
    "hinglish": " Jaise: {o}.",
}


_HEDGE_Q = {
    "friendly": "Is that a must-have at launch, or a nice-to-have for later?",
    "formal": "Is this required at launch, or optional for a later phase?",
    "hinglish": "Yeh launch par zaroori hai, ya baad mein bhi chalega?",
}


def _join_options(opts: list[str]) -> str:
    return " / ".join(opts[:3])


def build_questions(items: list[Item], graph: DecisionGraph, type_key: str) -> list[Question]:
    status = decision_status([i for i in items if i.label is not Label.MISSING])
    first_unclear: dict[str, Item] = {}
    for it in items:
        if it.label is Label.UNCLEAR and it.field not in first_unclear:
            first_unclear[it.field] = it

    pack_keys = [d.key for d in graph.pack(type_key)]
    candidates = list(dict.fromkeys(pack_keys + list(first_unclear)))  # pack order, then extra unclear fields

    questions: list[Question] = []
    for key in candidates:
        st = status.get(key, Label.MISSING)
        if st is Label.CONFIRMED:
            continue
        d = graph.decision(key)
        if d is None:
            continue
        score = d.impact * UNCERTAINTY[st] + 0.05 * graph.dependents(key, type_key)
        text: dict[str, str] = {}
        quote = None
        if st is Label.UNCLEAR:
            src = first_unclear[key]
            quote = src.quote.text if src.quote else src.value
            hedged = src.reason.startswith("The client sounds unsure")
            for tone in ("friendly", "formal", "hinglish"):
                if hedged:
                    text[tone] = _PREFIX[tone].format(q=quote) + _HEDGE_Q[tone]
                    continue
                base = d.questions[tone]
                if src.could_mean:  # keep only the first sentence, then offer concrete options
                    base = base.split("?")[0] + "?" if "?" in base else base
                    base += _OPTIONS[tone].format(o=_join_options(src.could_mean))
                t = _PREFIX[tone].format(q=quote) + base
                text[tone] = t
        else:
            text = {tone: d.questions[tone] for tone in ("friendly", "formal", "hinglish")}
        questions.append(Question(id=f"q-{key}", field=key, text=text, why=d.why, score=round(score, 3), based_on=st, quote=quote))

    questions.sort(key=lambda q: (-q.score, pack_keys.index(q.field) if q.field in pack_keys else 99))
    return questions[:MAX_QUESTIONS]
