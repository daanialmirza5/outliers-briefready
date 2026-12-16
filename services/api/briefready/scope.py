"""Scope-change guard: check a client's follow-up message against the agreed brief.

After the brief is agreed, clients keep asking for "one small thing". This compares a new message
with the agreed, confirmed points and sorts what it finds:

- new_work     something the agreed brief does not include ("can you also add a blog")
- change       an agreed single value is different now (deadline 15 Jan -> 5 Jan), old and new both quoted
- removal      an agreed point is dropped ("skip the gallery page")
- in_scope     the client mentions something already agreed (reassurance, no action needed)
- unclear_ask  an add-on request the extractors may not recognise ("one small thing...")

The same firewall as the brief: every flag quotes the message exactly, every "old" value quotes
the agreed documents. It then drafts a polite change-request message with placeholders for cost
and time; it never invents a price.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field

from .domain import PACK_ONLY
from .extract import extract_rules
from .graph import DecisionGraph, get_graph
from .guard import drop_injected
from .indic import DEV_WORD
from .models import Item, Label, Quote
from .text import clean_input
from .verify import quote_is_valid

Kind = Literal["new_work", "change", "removal", "in_scope", "unclear_ask"]

# fields where several agreed values live side by side; anything else holds one decision
MULTI = {"features", "references", "content", "scope", "channels", "brand_applications", "logo_variants", "data_sources",
         "kpis", "content_specs", "deliverables_format", "platform", "usage_rights"}

_CUES = re.compile(
    r"\b(?:one\s+(?:small|tiny|little|last|more)\s+(?:thing|change|request|addition)|small\s+(?:change|addition|request|thing)|"
    r"quick\s+(?:change|addition|thing)|one\s+more|(?:can|could|would)\s+you\s+(?:also|please\s+also)|"
    r"(?:should|must|can|could|will)\s+also|also\s+(?:add|do|put|make|include|send|want|need|give|design)|just\s+add|"
    r"ek\s+(?:chhota|chota)\s+sa|(?:chhota|chota)\s+sa\s+(?:kaam|change|badlav)|aur\s+bhi|bhi\s+(?:bana|daal|dal|add\s+kar)\s*do|"
    r"bas\s+ek)\b"
    rf"|(?<![\w{DEV_WORD}])(?:बस\s+एक|एक\s+छोटा\s+सा|छोटा\s+सा\s+बदलाव|और\s+भी|भी\s+(?:दिखा|डाल|बना|जोड़)\s*द[ोें])",
    re.IGNORECASE,
)
_REMOVE = re.compile(
    r"\b(?:drop|remove|skip|cancel|delete|leave\s+out|no\s+need\s+(?:for|of)|don'?t\s+need|do\s+not\s+need|forget)\s+"
    r"(?:the\s+|our\s+|that\s+|this\s+)?((?:[a-z][\w-]*\s+){0,3}?[a-z][\w-]*)(?=\s+(?:page|part|section|feature|screen|bit)\b|[,.;!]|\s*$)",
    re.IGNORECASE,
)
_STOP = {"the", "a", "an", "our", "my", "it", "this", "that", "part", "page", "section", "feature", "please", "and"}
# a feature and the page that holds it are the same agreed thing ("menu page" = the Menu page)
FEATURE_PAGE = {"digital menu": "menu", "photo gallery": "gallery", "blog": "blog", "table / appointment booking": "booking",
                "reviews / testimonials": "testimonials", "contact / enquiry form": "contact", "online store / cart": "shop"}


class ScopeFlag(BaseModel):
    kind: Kind
    field: str = ""
    field_label: str = ""
    value: str = ""
    quote: Quote
    old_value: str | None = None
    old_quote: str | None = None
    reason: str = ""


class ScopeSummary(BaseModel):
    new_work: int = 0
    changes: int = 0
    removals: int = 0
    in_scope: int = 0
    unclear_asks: int = 0


class ScopeCheckRequest(BaseModel):
    request: str = Field(max_length=8000)
    project_type: str
    items: list[Item]
    replies: list[str] = Field(default_factory=list, max_length=10)
    message: str = Field(min_length=1, max_length=8000)
    agreed_on: str | None = Field(default=None, max_length=40)  # shown in the draft, e.g. "12 Dec"


class ScopeCheckResponse(BaseModel):
    message: str
    doc: int  # quote.doc of the message (after the request and the replies)
    flags: list[ScopeFlag]
    summary: ScopeSummary
    draft: dict[str, str]


def _norm(v: str) -> str:
    v = re.sub(r"^(?:not needed:|used on:|pages:)\s*", "", v.strip(), flags=re.IGNORECASE)
    v = re.sub(r"\s+", " ", v).casefold()
    # one thing, several names: "Excel" = "Excel sheet" = "Excel files", "CSV" = "CSV export"
    return re.sub(r"\s+(?:sheets?|files?|exports?|data|system|software)$", "", v)


def _parts(field: str, value: str) -> list[str]:
    """Split a multi-value finding into the things it names ("Used on: cups, boxes" -> cups, boxes)."""
    v = _norm(value)
    if field in {"brand_applications", "pages"} or "," in v:
        return [p.strip() for p in re.split(r",|\band\b", v) if p.strip()]
    return [v]


def _quote_of(items: list[Item], field: str, value: str | None = None) -> str | None:
    for i in items:
        if i.field == field and i.quote and (value is None or _norm(i.value) == _norm(value)):
            return i.quote.text
    return None


def check_scope(
    request: str,
    project_type: str,
    agreed_items: list[Item],
    message: str,
    replies: list[str] | None = None,
    graph: DecisionGraph | None = None,
    agreed_on: str | None = None,
) -> ScopeCheckResponse:
    graph = graph or get_graph()
    replies = list(replies or [])
    message = clean_input(message)
    doc = len(replies) + 1
    in_pack = {d.key for d in graph.pack(project_type)}

    agreed = [i for i in agreed_items if i.label is Label.CONFIRMED and i.value.strip()]
    agreed_vals: dict[str, set[str]] = {}
    agreed_pages: set[str] = set()
    for i in agreed:
        if i.value.startswith("Not needed"):
            continue
        if i.field == "pages" and i.value.startswith("Pages:"):
            agreed_pages |= set(_parts("pages", i.value))
            continue
        agreed_vals.setdefault(i.field, set()).update(_parts(i.field, i.value) if i.field in MULTI else [_norm(i.value)])

    found = drop_injected(extract_rules(message), message)
    found = [f for f in found if not (f.field in PACK_ONLY and f.field not in in_pack)]
    flags: list[ScopeFlag] = []

    def label(field: str) -> str:
        d = graph.decision(field)
        return d.label if d else field.replace("_", " ").title()

    def add(kind: Kind, it: Item | None, field: str = "", value: str = "", reason: str = "", old: str | None = None,
            old_quote: str | None = None, span: tuple[int, int] | None = None) -> None:
        if it is not None and it.quote is not None:
            q = Quote(text=it.quote.text, start=it.quote.start, end=it.quote.end, doc=doc)
        else:
            s, e = span  # type: ignore[misc]
            q = Quote(text=message[s:e], start=s, end=e, doc=doc)
        if not quote_is_valid(message, q):  # firewall: no flag without the client's exact words
            return
        flags.append(ScopeFlag(kind=kind, field=field or (it.field if it else ""), field_label=label(field or (it.field if it else "")) if (field or it) else "",
                               value=value or (it.value if it else ""), quote=q, old_value=old, old_quote=old_quote, reason=reason))

    agreed_features = agreed_vals.get("features", set())
    page_of_feature = {FEATURE_PAGE[x] for x in agreed_features if x in FEATURE_PAGE}
    removed_spans: list[tuple[int, int]] = []

    for it in found:
        if it.label is not Label.CONFIRMED:
            continue
        f, v = it.field, it.value
        if v.startswith("Not needed"):
            gone = _norm(v)
            page = FEATURE_PAGE.get(gone)
            if gone in agreed_vals.get(f, set()) or (page and page in agreed_pages):
                as_page = page is not None and page in agreed_pages
                add("removal", it, field="pages" if as_page else f, value=f"Not needed: {page} page" if as_page else v,
                    reason="This was agreed; the client now wants it dropped.", old=page if as_page else gone,
                    old_quote=_quote_of(agreed, "pages" if as_page else f))
                removed_spans.append((it.quote.start, it.quote.end))
            continue
        if f == "pages" and v.startswith("Pages:"):
            names = _parts("pages", v)
            new = [n for n in names if n not in agreed_pages and n not in page_of_feature]
            if new:
                add("new_work", it, value="Pages: " + ", ".join(n.title() for n in new), reason="These pages are not in the agreed sitemap.")
            else:
                add("in_scope", it, reason="These pages are already agreed.")
            continue
        if f == "features" and FEATURE_PAGE.get(_norm(v)) in agreed_pages:
            add("in_scope", it, reason="Already agreed: it is one of the agreed pages.")
            continue
        if f in MULTI:
            parts = _parts(f, v)
            new = [p for p in parts if p not in agreed_vals.get(f, set())]
            if new:
                add("new_work", it, reason="Not part of the agreed brief.")
            else:
                add("in_scope", it, reason="Already part of the agreed brief.")
            continue
        old = agreed_vals.get(f)
        if not old:
            add("change", it, reason="Not agreed before; this adds a new condition to the brief.", old=None)
        elif _norm(v) in old:
            add("in_scope", it, reason="Same as agreed.")
        else:
            prev = next(i for i in agreed if i.field == f and not i.value.startswith("Not needed"))
            add("change", it, reason="Different from what was agreed.", old=prev.value, old_quote=prev.quote.text if prev.quote else None)

    # "drop the workout plan part": a removal named in the client's own words that also appear in the agreed text
    agreed_text = " ".join([request, *replies]).casefold()
    for m in _REMOVE.finditer(message):
        words = [w for w in m.group(1).casefold().split() if w not in _STOP]
        if not words or any(fl.kind == "removal" and fl.quote.start <= m.start() < fl.quote.end for fl in flags):
            continue
        phrase = " ".join(words)
        if phrase in agreed_text or all(re.search(rf"\b{re.escape(w)}\b", agreed_text) for w in words):
            field = "pages" if any(n in phrase for n in agreed_pages) and re.search(r"\bpage", message[m.end(): m.end() + 8], re.I) else "scope"
            add("removal", None, field=field, value=f"Drop: {phrase}", span=(m.start(), m.end()),
                reason="This was part of the agreed work; the client now wants it dropped.",
                old_quote=phrase if phrase in agreed_text else None)

    asked_until = -1
    for m in _CUES.finditer(message):
        if m.start() < asked_until:
            continue  # "one small thing, can you also..." is one ask, not two
        # quote the clause the cue opens, so the freelancer sees exactly what is being asked
        end = re.search(r"[.!?।\n]", message[m.end():])
        stop = m.end() + (end.start() if end else len(message) - m.end())
        asked_until = stop
        add("unclear_ask", None, value=message[m.start():stop].strip(), span=(m.start(), stop),
            reason="Sounds like an add-on request. Check whether it is in the agreed scope before saying yes.")

    # a page or feature mentioned inside a removal ("skip the gallery page") is not also "already agreed"
    def in_removed_clause(fl: ScopeFlag) -> bool:
        for s, e in removed_spans + [(fl2.quote.start, fl2.quote.end) for fl2 in flags if fl2.kind == "removal"]:
            clause_end = min([i for i in (message.find(c, e) for c in ".!?;,\n") if i != -1] or [len(message)])
            if s <= fl.quote.start <= clause_end:
                return True
        return False

    flags = [fl for fl in flags if not (fl.kind == "in_scope" and in_removed_clause(fl))]

    summary = ScopeSummary(
        new_work=sum(f.kind == "new_work" for f in flags), changes=sum(f.kind == "change" for f in flags),
        removals=sum(f.kind == "removal" for f in flags), in_scope=sum(f.kind == "in_scope" for f in flags),
        unclear_asks=sum(f.kind == "unclear_ask" for f in flags),
    )
    return ScopeCheckResponse(message=message, doc=doc, flags=flags, summary=summary, draft=draft_messages(flags, agreed_on))


def _line(f: ScopeFlag) -> str:
    if f.kind == "change" and f.old_value:
        return f"{f.field_label}: from {f.old_value} to {f.value} (you wrote “{f.quote.text}”)"
    if f.kind == "removal":
        return f"Leave out: {re.sub(r'^(?:Drop|Not needed):\s*', '', f.value)} (you wrote “{f.quote.text}”)"
    if f.kind == "change":
        return f"{f.field_label}: {f.value} (you wrote “{f.quote.text}”)"
    if f.kind == "unclear_ask":
        return f"“{f.quote.text}”"
    return f"{f.value} (you wrote “{f.quote.text}”)"


def draft_messages(flags: list[ScopeFlag], agreed_on: str | None = None) -> dict[str, str]:
    extra = [f for f in flags if f.kind in ("new_work", "change", "removal")]
    asks = [f for f in flags if f.kind == "unclear_ask"]
    covered = {(f.quote.start, f.quote.end) for f in extra}
    asks = [a for a in asks if not any(s <= a.quote.start < e or a.quote.start <= s < a.quote.end for s, e in covered)]
    when = f" on {agreed_on}" if agreed_on else ""
    if not extra and not asks:
        return {
            "friendly": "Thanks! That's already part of what we agreed, so nothing changes on the plan or the price.",
            "formal": "Thank you. This is within the agreed scope, so there is no change to the plan or the fee.",
            "hinglish": "Thanks! Ye already humare agreed plan mein hai, toh plan ya price mein koi change nahi.",
        }
    lines = "\n".join(f"• {_line(f)}" for f in [*extra, *asks])
    return {
        "friendly": (
            f"Hi! Thanks for the message. Here's what it changes in the brief we agreed{when}:\n{lines}\n\n"
            "Happy to take them on as an add-on: that would be [extra cost] and about [extra days] more. "
            "Shall I go ahead, or keep to the original plan for now?"
        ),
        "formal": (
            f"Thank you for your message. The following points change the scope agreed{when}:\n{lines}\n\n"
            "We can take these on as a change request at [extra cost], extending the timeline by approximately [extra days]. "
            "Please confirm whether you would like us to proceed."
        ),
        "hinglish": (
            f"Hi! Message ke liye thanks. Isse humare agreed brief{when} mein ye badlega:\n{lines}\n\n"
            "Ye add-on ke roop mein ho sakta hai: [extra cost] aur lagbhag [extra days] extra lagenge. "
            "Kya main aage badhun, ya abhi original plan pe hi chalein?"
        ),
    }
