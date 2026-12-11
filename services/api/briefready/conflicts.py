"""Conflict detector: statements in the client's own words that cannot all be true.

Runs after quote verification. Only Confirmed items from the same text (the
request, or one reply) are compared, and only when the clash is unambiguous:

- two budgets whose ranges don't overlap ("40k" ... "1 lakh");
- two deadlines more than a week apart ("by 20 January" ... "within 2 weeks");
- a feature both asked for and excluded ("online ordering" ... "no online ordering");
- a page count smaller than the pages listed ("3 pages" ... "Home, About, Menu, Contact, Gallery").

Both sides of a contradiction become Unclear and share a ``conflict`` id, so
neither reaches the brief until the client (or the freelancer) picks one. Misses
go the safe way: when in doubt, nothing is flagged.

Separately, ``risks`` flags a small budget next to features that usually cost
more. That is advice for the freelancer, never a change to the client's words.
"""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import date, timedelta

from .graph import DecisionGraph
from .models import Conflict, Item, Label, Source
from .text import sentences

I = re.IGNORECASE  # noqa: E741

HEDGE_OPTIONS = ["Must-have at launch", "Nice to have later", "Not needed"]

# ------------------------------------------------------------------ money
_UNITS = {"k": 1e3, "thousand": 1e3, "l": 1e5, "lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5,
          "cr": 1e7, "crore": 1e7, "crores": 1e7}
_NUM_UNIT = re.compile(r"(\d+(?:,\d{2,3})*(?:\.\d+)?)\s*(k|thousand|lakhs?|lacs?|l|cr|crores?)?\b", I)
_CAP = re.compile(r"\b(?:under|below|up\s?to|max(?:imum)?|within|less\s+than|not\s+more\s+than)\b", I)
_ABOUT = re.compile(r"\b(?:around|approx\.?|approximately|about|roughly)\b|~", I)
_PER_UNIT = re.compile(r"^\s*(?:per|/|a\s+month|monthly|each|every|p\.?m\.?|for\s+(?:each|every))\b", I)
_BUDGET_WORDS = re.compile(r"\b(?:budget|cost|price|pay|spend|afford|charge|quote|kharcha|paisa|paise|rate)\b", I)
_OTHER_MONEY = re.compile(r"\b(?:maintenance|amc|hosting|domain|per\s+month|monthly|salary|revenue|turnover|ads?|marketing)\b", I)


def money_range(value: str) -> tuple[float, float] | None:
    """Rupee range a budget phrase allows, or None if it can't be read safely."""
    if "$" in value:
        return None
    hits = list(_NUM_UNIT.finditer(value))
    if not hits:
        return None
    unit_after = next((m.group(2) for m in reversed(hits) if m.group(2)), None)
    nums = []
    for m in hits[:2]:
        unit = (m.group(2) or unit_after or "").casefold()
        nums.append(float(m.group(1).replace(",", "")) * _UNITS.get(unit, 1.0))
    if len(nums) == 2:
        return min(nums), max(nums)
    v = nums[0]
    if _CAP.search(value):
        return 0.0, v
    if _ABOUT.search(value):
        return v * 0.85, v * 1.15
    return v * 0.95, v * 1.05


# ------------------------------------------------------------------ dates
_REL = re.compile(r"within\s+(\d+)\s+(day|week|month)s?", I)
_DAYS = {"day": 1, "week": 7, "month": 30}
_STAGED = re.compile(r"\b(?:phase|first|stage|demo|draft|mock-?up|design|prototype|beta|part|version|v1|then|after\s+that|logo)\b", I)


_MON = {m: n for n, names in enumerate(
    [("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"), ("may",), ("jun", "june"),
     ("jul", "july"), ("aug", "august"), ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
     ("dec", "december")], 1) for m in names}
_MONTH_RX = "|".join(sorted(_MON, key=len, reverse=True))
_D_MON = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({_MONTH_RX})\b(?:,?\s+(\d{{4}}))?", I)
_MON_D = re.compile(rf"\b({_MONTH_RX})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s+(\d{{4}}))?", I)
_NUMERIC = re.compile(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?\b")


def _future(day: int, month: int, year: str | None, today: date) -> date | None:
    try:
        if year:
            y = int(year)
            return date(y + 2000 if y < 100 else y, month, day)
        d = date(today.year, month, day)
        return d if d >= today else date(today.year + 1, month, day)
    except ValueError:
        return None


def deadline_date(value: str, today: date) -> date | None:
    """A calendar date for a deadline phrase, or None when it is too loose to compare ("next month", "Diwali")."""
    m = _REL.search(value)
    if m:
        return today + timedelta(days=int(m.group(1)) * _DAYS[m.group(2).casefold()])
    if m := _D_MON.search(value):
        return _future(int(m.group(1)), _MON[m.group(2).casefold()], m.group(3), today)
    if m := _MON_D.search(value):
        return _future(int(m.group(2)), _MON[m.group(1).casefold()], m.group(3), today)
    if m := _NUMERIC.search(value):  # Indian order: day first
        return _future(int(m.group(1)), int(m.group(2)), m.group(3), today)
    return None


# ------------------------------------------------------------------ helpers
def _sentence(doc: str, start: int) -> str:
    for s, e in sentences(doc):
        if s <= start < e:
            return doc[s:e]
    return doc


def _feature_name(value: str) -> str:
    return re.sub(r"^(?:not needed|later phase):\s*", "", value, flags=I).strip().casefold()


def _pages_named(value: str) -> int:
    return len([p for p in value.removeprefix("Pages:").split(",") if p.strip()]) if value.startswith("Pages:") else 0


def _page_count(value: str) -> int | None:
    m = re.fullmatch(r"(\d+) pages?", value)
    return int(m.group(1)) if m else None


def _q(it: Item) -> str:
    return it.quote.text if it.quote else it.value


# ------------------------------------------------------------------ detection
def _pairs(items: list[Item], docs: list[str], today: date) -> list[tuple[str, list[Item]]]:
    """(kind, items) for every clash found among confirmed items of one document."""
    out: list[tuple[str, list[Item]]] = []
    by_doc_field: dict[tuple[int, str], list[Item]] = defaultdict(list)
    for it in items:
        if it.label is Label.CONFIRMED and it.source is not Source.USER and it.quote and it.conflict is None:
            by_doc_field[(it.quote.doc, it.field)].append(it)

    for (doc_i, fld), group in by_doc_field.items():
        doc = docs[doc_i] if doc_i < len(docs) else ""
        if fld == "budget":
            ranged = []
            for it in group:
                assert it.quote is not None
                sent = _sentence(doc, it.quote.start)
                after = doc[it.quote.end : it.quote.end + 20]
                r = money_range(it.value)
                if r and _BUDGET_WORDS.search(sent) and not _OTHER_MONEY.search(sent) and not _PER_UNIT.search(after):
                    ranged.append((it, r))
            for a in range(len(ranged)):
                for b in range(a + 1, len(ranged)):
                    (ia, ra), (ib, rb) = ranged[a], ranged[b]
                    if ra[1] < rb[0] or rb[1] < ra[0]:
                        out.append(("budget", [ia, ib]))
                        break
                else:
                    continue
                break
        elif fld == "deadline":
            dated = []
            for it in group:
                assert it.quote is not None
                if _STAGED.search(_sentence(doc, it.quote.start)):
                    continue  # "design by Monday, site by March" is a plan, not a clash
                d = deadline_date(it.value, today)
                if d:
                    dated.append((it, d))
            for a in range(len(dated)):
                for b in range(a + 1, len(dated)):
                    (ia, da), (ib, db) = dated[a], dated[b]
                    if abs((da - db).days) > 7:
                        out.append(("deadline", [ia, ib]))
                        break
                else:
                    continue
                break
        elif fld == "features":
            wanted = {_feature_name(i.value): i for i in group if not i.value.startswith(("Not needed", "Later phase"))}
            for it in group:
                if it.value.startswith("Not needed") and _feature_name(it.value) in wanted:
                    out.append(("feature", [wanted[_feature_name(it.value)], it]))
        elif fld == "pages":
            counts = [(i, _page_count(i.value)) for i in group]
            named = [(i, _pages_named(i.value)) for i in group]
            for ic, n in counts:
                if n is None:
                    continue
                for il, k in named:
                    if k > n and "etc" not in doc[il.quote.start : il.quote.end + 8].casefold():  # type: ignore[union-attr]
                        out.append(("pages", [ic, il]))
                        break
    return out


def _reason(kind: str, others: list[Item]) -> str:
    other = " and ".join(f'"{_q(o)}"' for o in others)
    return {
        "budget": f"The client also gave a different budget, {other}. Both can't be right.",
        "deadline": f"The client also gave a different date, {other}. Both can't be right.",
        "feature": f"The client also wrote {other}, so it's not clear whether this is wanted.",
        "pages": f"The page count and the pages listed ({other}) don't match.",
    }[kind]


def detect(items: list[Item], docs: list[str], today: date | None = None) -> list[Item]:
    """Mark contradictions: every side becomes Unclear, shares a conflict id, and offers the others as choices."""
    today = today or date.today()
    clashes = _pairs(items, docs, today)
    if not clashes:
        return items
    used = {i.conflict for i in items if i.conflict}
    update: dict[str, dict] = {}
    n = 0
    for kind, group in clashes:
        if any(g.id in update for g in group):
            continue
        n += 1
        while f"x-{group[0].field}-{n}" in used:
            n += 1
        cid = f"x-{group[0].field}-{n}"
        for g in group:
            others = [o for o in group if o is not g]
            could = HEDGE_OPTIONS if kind == "feature" else list(dict.fromkeys(x.value for x in group))
            update[g.id] = {"label": Label.UNCLEAR, "conflict": cid, "reason": _reason(kind, others), "could_mean": could}
    return [i.model_copy(update=update[i.id]) if i.id in update else i for i in items]


def resolve(items: list[Item]) -> list[Item]:
    """Settle conflicts the user or a later reply already decided.

    A group is settled when one side was chosen by the user, or when one side was
    removed (the user deleted the wrong one). Settled groups drop their other sides
    and lose the conflict mark.
    """
    groups: dict[str, list[Item]] = defaultdict(list)
    for it in items:
        if it.conflict:
            groups[it.conflict].append(it)
    drop: set[str] = set()
    clear: dict[str, dict] = {}
    for _cid, group in groups.items():
        chosen = [g for g in group if g.source is Source.USER and g.label is Label.CONFIRMED]
        if chosen:
            drop.update(g.id for g in group if g not in chosen)
            clear.update({c.id: {"conflict": None} for c in chosen})
        elif len(group) == 1:  # the other side was deleted: the remaining statement stands
            g = group[0]
            clear[g.id] = {"conflict": None, "label": Label.CONFIRMED, "reason": "", "could_mean": []}
    return [i.model_copy(update=clear[i.id]) if i.id in clear else i for i in items if i.id not in drop]


# ------------------------------------------------------------------ risks
_HEAVY = {"Online store / cart", "Online payments", "User login / accounts", "Admin panel", "Delivery tracking", "Online ordering"}
_SMALL_SITE = 15_000
_SMALL_APP = 40_000


def _rupees(v: float) -> str:
    if v >= 1e5:
        return f"₹{v / 1e5:g} lakh"
    return f"₹{round(v / 1000):g}k" if v >= 1000 else f"₹{v:g}"


def risks(items: list[Item], type_key: str) -> list[Conflict]:
    budgets = [(i, money_range(i.value)) for i in items if i.field == "budget" and i.label is Label.CONFIRMED]
    budgets = [(i, r) for i, r in budgets if r]
    if len(budgets) != 1:
        return []
    it, (_lo, hi) = budgets[0]
    heavy = [i for i in items if i.field == "features" and i.label is Label.CONFIRMED and i.value in _HEAVY]
    limit = _SMALL_APP if type_key == "mobile_app" else _SMALL_SITE
    if hi > limit or not (heavy or type_key == "mobile_app"):
        return []
    what = ", ".join(h.value.lower() for h in heavy[:3]) or "a mobile app"
    return [Conflict(
        id="risk-budget-scope", kind="risk", field="budget", field_label="Budget",
        message=(f"The budget is “{_q(it)}” and the client wants {what}. Work like this usually costs more than "
                 f"{_rupees(limit)}, so check the budget covers it before you quote, or offer a smaller first phase."),
        quotes=[_q(it), *[_q(h) for h in heavy[:3]]],
        item_ids=[it.id, *[h.id for h in heavy[:3]]],
    )]


def summarize(items: list[Item], graph: DecisionGraph, type_key: str) -> list[Conflict]:
    out: list[Conflict] = []
    groups: dict[str, list[Item]] = defaultdict(list)
    for it in items:
        if it.conflict:
            groups[it.conflict].append(it)
    for cid, group in groups.items():
        d = graph.decision(group[0].field)
        label = d.label if d else group[0].field.replace("_", " ").title()
        quotes = [_q(g) for g in group]
        out.append(Conflict(
            id=cid, kind="contradiction", field=group[0].field, field_label=label,
            message=f"{label}: the client wrote " + " and also ".join(f'"{q}"' for q in quotes) + ". Ask which one is right.",
            quotes=quotes, item_ids=[g.id for g in group],
        ))
    return out + risks(items, type_key)
