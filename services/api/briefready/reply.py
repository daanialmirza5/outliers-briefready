"""Client-reply loop: fold the client's answer back into the findings.

The freelancer sends the numbered questions, the client answers ("1. 5 pages
2. yes, at launch ..."), and the reply is pasted back in. Every new finding is
quoted from the reply itself (``Quote.doc`` = reply number), so the same
firewall applies: nothing enters the brief unless the client wrote it.

Two sources of findings, merged:
- numbered answers, matched to the question list in the order it was sent;
- the normal extractors (rules, plus AI when configured) run over the whole reply,
  which catches answers written as free text ("budget is 40k, need it by 20 Jan").
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass

from .ai_extract import ai_extract, merge
from .extract import HEDGE, _cap, extract_rules
from .gaps import decision_status
from .graph import DecisionGraph, get_graph
from .guard import drop_injected, injection_spans
from .lexicon import load_lexicon
from .llm import ai_available
from .models import AnalyzeResponse, Change, Item, Label, QuestionRef, Quote, Source
from .pii import mask
from .pipeline import recompose, sanitize_quotes
from .text import clean_input

I = re.IGNORECASE  # noqa: E741  (same short flag name as extract.py)
NUMBERED = re.compile(r"^[ \t]*(?:q(?:uestion)?\.?\s*)?(\d{1,2})\s*[.):\-–]\s*(\S.*?)\s*$", re.M | I)
YES = re.compile(r"^(?:yes|yeah|yep|yup|sure|ok(?:ay)?|haa?n?|ji|bilkul|definitely|of course|must|needed|required|zaroor)\b", I)
NO = re.compile(r"^(?:no|nope|nah|nahi|nahin|not\s+needed|not\s+required|skip|none|don'?t\s+need)\b", I)
LATER = re.compile(r"\b(?:later|baad\s+mein|phase\s*(?:2|two)|next\s+phase|in\s+(?:the\s+)?future|after\s+launch)\b", I)
# the helper verb opens a clause: "Do you...", "After launch, will you..." (but not "By what date do you...")
YESNO_Q = re.compile(r"(?:^|[,.?]\s*)(?:do|does|did|will|would|should|is|are|can|could|have|has|shall)\s+(?:you|we|it|they|there)\b", I)
EITHER_OR = re.compile(r",\s*or\b|\bor\s+(?:should|would|will|do|shall|can|someone|is|are)\b", I)  # "you, or someone else?"
HEDGE_OPTIONS = ["Must-have at launch", "Nice to have later", "Not needed"]
# something concrete: a number, a link, a named reference, a colour
SPECIFIC = re.compile(r"\d|https?://|\b\w+\.(?:com|in|io|co)\b|(?-i:\blike\s+[A-Z])|\b(?:black|white|blue|green|red|yellow|orange|pink|purple|brown|grey|gray|gold|beige|maroon|navy)\b", I)

# fields where several confirmed values can coexist; every other field holds one decision
MULTI = {"features", "references", "content", "pages"}


@dataclass
class _Found:
    item: Item
    resolves: str | None = None  # id of the existing unclear item this answer settles


def _span_strip(text: str, s: int, e: int) -> tuple[int, int]:
    while e > s and text[e - 1] in " .,;!":
        e -= 1
    return s, e


def _match_option(answer: str, options: list[str]) -> str | None:
    from rapidfuzz import fuzz

    a = answer.casefold()
    best, score = None, 0.0
    for opt in options:
        o = opt.casefold()
        sc = 100.0 if (o in a or (len(a) >= 6 and a in o)) else fuzz.token_set_ratio(a, o)
        if sc > score:
            best, score = opt, sc
    return best if score >= 85 else None


def _covered(hits: list[Item], field: str, s: int, e: int) -> float:
    """Share of the answer span that confirmed findings about *other* fields explain.

    "Online ordering and a contact form" is two feature hits; together they cover most
    of the answer even though neither does alone.
    """
    chars: set[int] = set()
    for h in hits:
        if h.label is Label.CONFIRMED and h.field != field and h.quote:
            chars.update(range(max(s, h.quote.start), min(e, h.quote.end)))
    letters = sum(1 for k in range(s, e) if k in chars)
    return letters / max(1, e - s)


def _answer(reply: str, s: int, e: int, n: int, q: QuestionRef, items: list[Item], doc: int) -> _Found | None:
    """Turn the answer to question ``n`` into one finding about ``q.field``."""
    s, e = _span_strip(reply, s, e)
    text = reply[s:e]
    if not text or not q.field:
        return None
    quote = Quote(text=text, start=s, end=e, doc=doc)
    target = next(
        (i for i in items if i.label is Label.UNCLEAR and i.field == q.field and (q.quote is None or (i.quote and i.quote.text == q.quote))),
        None,
    )

    def make(label: Label, value: str, reason: str = "", could: list[str] | None = None) -> _Found:
        it = Item(id=f"a{doc}-{n}", field=q.field, label=label, value=value, quote=quote, source=Source.RULES,
                  reason=reason or f"Answer to question {n}.", could_mean=could or [], verified=True)
        return _Found(it, target.id if target and label is Label.CONFIRMED else None)

    short = len(text.split()) <= 3
    # "something nice and modern": a few words, still only vague ones, nothing concrete to hold on to
    if not short and len(text.split()) <= 6 and load_lexicon().find(text) and not SPECIFIC.search(text):
        short = True
    if target and target.could_mean == HEDGE_OPTIONS:  # "Should X be must-have at launch?"
        if LATER.search(text):
            return make(Label.CONFIRMED, f"Later phase: {target.value}")
        if NO.match(text):
            return make(Label.CONFIRMED, f"Not needed: {target.value}")
        if YES.match(text):
            return make(Label.CONFIRMED, target.value)
        return make(Label.UNCLEAR, target.value, "The answer doesn't say yes or no yet.", HEDGE_OPTIONS)
    if HEDGE.search(text) or (short and load_lexicon().find(text)):  # "maybe", or just "modern" again
        could = target.could_mean if target else []
        return make(Label.UNCLEAR, _cap(text), "The answer is still open to interpretation.", could)
    if short and (YES.match(text) or NO.match(text)):
        if YESNO_Q.search(q.text.strip()) and not EITHER_OR.search(q.text):
            return make(Label.CONFIRMED, "Yes" if YES.match(text) else "No")
        return make(Label.UNCLEAR, _cap(text), f'"{text}" doesn\'t say what was chosen.')
    return make(Label.CONFIRMED, _cap(text)[:160])


def _reply_findings(reply: str, doc: int, items: list[Item], questions: list[QuestionRef], graph: DecisionGraph, type_key: str):
    rule_items = [
        i.model_copy(update={"id": f"c{doc}-{i.id}", "quote": i.quote.model_copy(update={"doc": doc}) if i.quote else None})
        for i in drop_injected(extract_rules(reply), reply)
    ]
    injected = injection_spans(reply)
    found: list[_Found] = []
    covered: set[str] = set()
    for m in NUMBERED.finditer(reply):
        n = int(m.group(1))
        if not 1 <= n <= len(questions):
            continue
        q = questions[n - 1]
        if not q.field:
            continue
        s, e = _span_strip(reply, m.start(2), m.end(2))
        if any(s < ie and is_ < e for is_, ie in injected):
            continue
        answer = reply[s:e]
        in_span = [i for i in rule_items if i.quote and s <= i.quote.start < e]
        same = [i for i in in_span if i.field == q.field]
        target = next((t for t in items if t.label is Label.UNCLEAR and t.field == q.field
                       and (q.quote is None or (t.quote and t.quote.text == q.quote))), None)

        # 1. the client picked one of the options we offered ("Minimal, lots of white space")
        option = _match_option(answer, target.could_mean if target else [])
        if option and target and target.could_mean != HEDGE_OPTIONS:
            quote = Quote(text=answer, start=s, end=e, doc=doc)
            found.append(_Found(Item(id=f"a{doc}-{n}", field=q.field, label=Label.CONFIRMED, value=option, quote=quote,
                                     reason=f"Answer to question {n}.", verified=True), target.id))
            covered.update(i.id for i in same)
            continue
        # 2. an extractor already understood this answer for the asked field: keep its more precise value
        if any(i.label is Label.CONFIRMED for i in same):
            for h in same:
                found.append(_Found(h, target.id if target and h.label is Label.CONFIRMED else None))
                covered.add(h.id)
            continue
        # 3. the answer is clearly about something else ("Around 40k" under the features question):
        #    the numbering is off, so trust what the words say and let the extractors handle it
        if _covered(in_span, q.field, s, e) >= 0.5 or (same and not target):
            continue
        # 4. read it as the answer to the question that was asked
        f = _answer(reply, s, e, n, q, items, doc)
        if f and not (f.item.label is Label.UNCLEAR and same):  # the extractor's unclear finding already says it
            found.append(f)
            if f.item.label is Label.CONFIRMED:
                covered.update(i.id for i in same)  # vague words inside a specific answer are not open points
    found += [_Found(i) for i in rule_items if i.id not in covered]

    provider = None
    if ai_available():
        try:
            m = mask(reply)
            ai_items, _rejected, provider = ai_extract(reply, m.text, m.mapping, graph, type_key)
            ai_items = [i.model_copy(update={"id": f"c{doc}-{i.id}", "quote": i.quote.model_copy(update={"doc": doc})}) for i in ai_items if i.quote]
            have = [f.item for f in found]
            found += [_Found(i) for i in merge(have, ai_items) if i not in have]
        except Exception:
            provider = None
    return found, provider


def _same(a: str, b: str) -> bool:
    norm = lambda s: re.sub(r"^(?:not needed|later phase):\s*", "", s.casefold()).strip()  # noqa: E731
    return norm(a) == norm(b)


def apply_reply(
    request: str,
    project_type: str,
    items: list[Item],
    replies: list[str],
    reply: str,
    questions: list[QuestionRef],
    graph: DecisionGraph | None = None,
) -> AnalyzeResponse:
    graph = graph or get_graph()
    t0 = time.perf_counter()
    reply = clean_input(reply)
    doc = len(replies) + 1
    docs = [request, *replies, reply]
    current = [i for i in sanitize_quotes(items, docs) if i.label is not Label.MISSING]
    before = decision_status(current)
    found, provider = _reply_findings(reply, doc, current, questions, graph, project_type)

    changes: list[Change] = []
    for f in found:
        ni = f.item
        d = graph.decision(ni.field)
        label = d.label if d else ni.field.replace("_", " ").title()
        status = decision_status(current).get(ni.field)
        if ni.label is Label.CONFIRMED:
            if ni.field in MULTI:
                if any(c.field == ni.field and c.label is Label.CONFIRMED and c.value.casefold() == ni.value.casefold() for c in current):
                    current = [c for c in current if c.id != f.resolves]
                    continue  # already known, nothing changed
                # settle the unclear item this answers, and replace an older version of the same value
                current = [c for c in current if not (c.id == f.resolves or (c.field == ni.field and _same(c.value, ni.value)))]
            else:
                current = [c for c in current if c.field != ni.field]
            kind = "answered" if status is None else "clarified" if status is Label.UNCLEAR else "updated"
            if status is Label.CONFIRMED and ni.field in MULTI:
                kind = "added"
            current.append(ni)
            changes.append(Change(field=ni.field, field_label=label, kind=kind, before=before.get(ni.field), after=Label.CONFIRMED,
                                  value=ni.value, quote=ni.quote.text if ni.quote else None))
        else:
            if status is Label.CONFIRMED:
                continue  # an unsure remark never downgrades something the client already settled
            if any(c.field == ni.field and c.quote and ni.quote and c.quote.text.casefold() == ni.quote.text.casefold() for c in current):
                continue
            current.append(ni)
            changes.append(Change(field=ni.field, field_label=label, kind="still_open", before=before.get(ni.field), after=Label.UNCLEAR,
                                  value=ni.value, quote=ni.quote.text if ni.quote else None))

    res = recompose(request, project_type, current, graph=graph, replies=docs[1:], stage="reply")
    res.changes = changes
    res.meta.stages = [res.meta.stages[0].model_copy(update={"ms": round((time.perf_counter() - t0) * 1000, 2)})]
    if provider:
        res.meta.mode, res.meta.ai_provider = "ai", provider
    return res
