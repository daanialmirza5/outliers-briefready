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


_CONFLICT_Q = {
    "friendly": 'You mentioned both {a} and {b}. Which one should we go with?',
    "formal": 'The message mentions both {a} and {b}. Could you confirm which one applies?',
    "hinglish": 'Aapne {a} aur {b} dono likha hai. Inme se final kaunsa hai?',
}
_CONFLICT_FEATURE_Q = {
    "friendly": 'You mentioned {a} but also {b}. Do you need {f} at launch, later, or not at all?',
    "formal": 'The message says {a} and also {b}. Is {f} required at launch, in a later phase, or not at all?',
    "hinglish": 'Aapne {a} aur {b} dono likha hai. {F} launch par chahiye, baad mein, ya bilkul nahi?',
}
CONFLICT_BONUS = 1.0  # a contradiction blocks the quote more than any single open point


def _conflict_questions(items: list[Item], graph: DecisionGraph, type_key: str) -> list[Question]:
    groups: dict[str, list[Item]] = {}
    for it in items:
        if it.conflict and it.label is Label.UNCLEAR:
            groups.setdefault(it.conflict, []).append(it)
    out = []
    for cid, group in groups.items():
        if len(group) < 2:
            continue
        first, second = group[0], group[1]
        d = graph.decision(first.field)
        a = f'"{first.quote.text if first.quote else first.value}"'
        b = f'"{second.quote.text if second.quote else second.value}"'
        if first.field == "features":
            f = first.value.split(":", 1)[-1].strip().lower()
            text = {t: q.format(a=a, b=b, f=f, F=f[:1].upper() + f[1:]) for t, q in _CONFLICT_FEATURE_Q.items()}
        else:
            text = {t: q.format(a=a, b=b) for t, q in _CONFLICT_Q.items()}
        impact = d.impact if d else first.impact
        score = impact + CONFLICT_BONUS + (0.05 * graph.dependents(first.field, type_key) if d else 0)
        out.append(Question(id=f"q-{cid}", field=first.field, text=text, why="The client said two different things; the quote depends on which is right.",
                            score=round(score, 3), based_on=Label.UNCLEAR, quote=first.quote.text if first.quote else None,
                            options=list(first.could_mean)))
    return out


def build_questions(items: list[Item], graph: DecisionGraph, type_key: str) -> list[Question]:
    status = decision_status([i for i in items if i.label is not Label.MISSING])
    conflict_qs = _conflict_questions(items, graph, type_key)
    first_unclear: dict[str, Item] = {}
    for it in items:
        if it.label is Label.UNCLEAR and it.field not in first_unclear and not it.conflict:
            first_unclear[it.field] = it

    pack_keys = [d.key for d in graph.pack(type_key)]
    candidates = list(dict.fromkeys(pack_keys + list(first_unclear)))  # pack order, then extra unclear fields

    questions: list[Question] = list(conflict_qs)
    for key in candidates:
        st = status.get(key, Label.MISSING)
        if st is Label.CONFIRMED:
            continue
        if st is Label.UNCLEAR and key not in first_unclear:
            continue  # only conflict items are unclear here, and their question is already asked
        d = graph.decision(key)
        if d is None:
            continue
        score = d.impact * UNCERTAINTY[st] + 0.05 * graph.dependents(key, type_key)
        text: dict[str, str] = {}
        quote = None
        options, multi = list(d.options), d.multi
        if st is Label.UNCLEAR:
            src = first_unclear[key]
            if src.could_mean:
                options, multi = list(src.could_mean), False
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
        questions.append(Question(id=f"q-{key}", field=key, text=text, why=d.why, score=round(score, 3), based_on=st, quote=quote,
                                  options=options, multi=multi))

    order = lambda q: (-q.score, pack_keys.index(q.field) if q.field in pack_keys else 99)  # noqa: E731
    questions.sort(key=order)
    # The freelancer's own usual questions ("u-...") are always asked; the cap keeps the built-in ones short.
    built_in = [q for q in questions if not q.field.startswith("u-")][:MAX_QUESTIONS]
    usual = [q for q in questions if q.field.startswith("u-")]
    return sorted(built_in + usual, key=order)
