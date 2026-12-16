"""The 8-stage brief pipeline as a LangGraph state graph.

intake -> classify -> (extract_rules || extract_ai) -> verify -> [retry_ai -> verify]
       -> conflicts -> label_gaps -> rank -> compose

The AI branch is optional. If no provider is configured, or it fails, the
rules branch alone still produces a complete brief.
"""

from __future__ import annotations

import operator
import time
from collections.abc import Callable
from functools import lru_cache
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

from .ai_extract import ai_extract, merge
from .compose import build_checklist, compose_brief, confirmed_only, counts
from .conflicts import detect, resolve, summarize
from .extract import extract_rules
from .gaps import find_gaps
from .graph import DecisionGraph, classify, get_graph
from .guard import check_injection, drop_injected
from .llm import ai_available
from .models import AnalyzeResponse, Brief, ChecklistItem, Conflict, Counts, Item, Meta, Question, StageTiming
from .pii import mask
from .text import clean_input

MAX_AI_RETRIES = 1


class State(TypedDict, total=False):
    request: str
    forced_type: str | None
    masked: str
    pii_map: dict[str, str]
    injection: list[str]
    project_type: str
    rules_items: list[Item]
    ai_items: list[Item]
    ai_rejected: list[str]
    ai_attempts: int
    provider: str | None
    items: list[Item]
    questions: list[Question]
    checklist: list[ChecklistItem]
    brief: Brief
    counts: Counts
    conflicts: list[Conflict]
    timings: Annotated[list[StageTiming], operator.add]
    warnings: Annotated[list[str], operator.add]


def _timed(name: str, fn: Callable[[State], dict[str, Any]]) -> Callable[[State], dict[str, Any]]:
    def run(state: State) -> dict[str, Any]:
        t0 = time.perf_counter()
        out = fn(state)
        out = dict(out)
        out["timings"] = [StageTiming(stage=name, ms=round((time.perf_counter() - t0) * 1000, 2))]
        return out

    return run


def build_app(graph: DecisionGraph):
    def intake(s: State) -> dict[str, Any]:
        text = clean_input(s["request"])
        m = mask(text)
        inj = check_injection(text)
        warn = ["The request contains text that looks like instructions to an AI. It was treated as plain data."] if inj else []
        return {"request": text, "masked": m.text, "pii_map": m.mapping, "injection": inj, "warnings": warn}

    def classify_node(s: State) -> dict[str, Any]:
        forced = s.get("forced_type")
        keys = {t.key for t in graph.all_types()}
        return {"project_type": forced if forced in keys else classify(s["request"], graph)}

    def rules_node(s: State) -> dict[str, Any]:
        return {"rules_items": extract_rules(s["request"]) + custom_mentions(s["request"], graph, s["project_type"])}

    def ai_node(s: State) -> dict[str, Any]:
        if not ai_available():
            return {"ai_items": [], "ai_rejected": [], "ai_attempts": 0, "provider": None}
        try:
            items, rejected, provider = ai_extract(s["request"], s["masked"], s["pii_map"], graph, s["project_type"])
            return {"ai_items": items, "ai_rejected": rejected, "ai_attempts": 1, "provider": provider}
        except Exception as exc:
            return {"ai_items": [], "ai_rejected": [], "ai_attempts": 0, "provider": None,
                    "warnings": [f"AI extraction unavailable ({type(exc).__name__}); rules-only result shown."]}

    def retry_node(s: State) -> dict[str, Any]:
        try:
            items, rejected, provider = ai_extract(
                s["request"], s["masked"], s["pii_map"], graph, s["project_type"], feedback=s.get("ai_rejected")
            )
            keep = {(i.field, i.value) for i in s.get("ai_items", [])}
            merged = s.get("ai_items", []) + [i for i in items if (i.field, i.value) not in keep]
            return {"ai_items": merged, "ai_rejected": rejected, "ai_attempts": s.get("ai_attempts", 1) + 1, "provider": provider}
        except Exception:
            return {"ai_attempts": s.get("ai_attempts", 1) + 1, "ai_rejected": []}

    def verify_node(s: State) -> dict[str, Any]:
        # rules items are exact by construction; AI items were verified in ai_extract.
        # Anything quoted from an injection sentence is dropped: it is an instruction, not a requirement.
        return {"items": drop_injected(merge(s.get("rules_items", []), s.get("ai_items", [])), s["request"])}

    def needs_retry(s: State) -> str:
        if s.get("ai_rejected") and 0 < s.get("ai_attempts", 0) <= MAX_AI_RETRIES:
            return "retry_ai"
        return "conflicts"

    def conflicts_node(s: State) -> dict[str, Any]:
        return {"items": detect(s["items"], [s["request"]])}

    def gaps_node(s: State) -> dict[str, Any]:
        return {"items": find_gaps(s["items"], graph, s["project_type"])}

    def rank_node(s: State) -> dict[str, Any]:
        from .rank import build_questions

        return {"questions": build_questions(s["items"], graph, s["project_type"])}

    def compose_node(s: State) -> dict[str, Any]:
        items, t = s["items"], s["project_type"]
        brief = compose_brief(confirmed_only(items), graph, t, s["request"], s["questions"])
        return {"brief": brief, "checklist": build_checklist(items, graph, t), "counts": counts(items, graph, t),
                "conflicts": summarize(items, graph, t)}

    g = StateGraph(State)
    for name, fn in [
        ("intake", intake), ("classify", classify_node), ("extract_rules", rules_node), ("extract_ai", ai_node),
        ("verify", verify_node), ("retry_ai", retry_node), ("conflicts", conflicts_node), ("label_gaps", gaps_node), ("rank", rank_node),
        ("compose", compose_node),
    ]:
        g.add_node(name, _timed(name, fn))
    g.add_edge(START, "intake")
    g.add_edge("intake", "classify")
    g.add_edge("classify", "extract_rules")
    g.add_edge("classify", "extract_ai")
    g.add_edge(["extract_rules", "extract_ai"], "verify")
    g.add_conditional_edges("verify", needs_retry, {"retry_ai": "retry_ai", "conflicts": "conflicts"})
    g.add_edge("retry_ai", "verify")
    g.add_edge("conflicts", "label_gaps")
    g.add_edge("label_gaps", "rank")
    g.add_edge("rank", "compose")
    g.add_edge("compose", END)
    return g.compile()


def custom_mentions(text: str, graph: DecisionGraph, type_key: str) -> list[Item]:
    """A usual question the client already touches on becomes Unclear with their words, never Confirmed.

    The keywords say the topic came up, not what the client decided, so the freelancer still confirms it.
    """
    import re

    from .indic import DEV_WORD
    from .models import Label, Quote, Source

    if not hasattr(graph, "custom_for"):
        return []
    out: list[Item] = []
    for c in graph.custom_for(type_key):
        for kw in c.keywords:
            kw = kw.strip()
            if not kw:
                continue
            m = re.search(rf"(?<![\w{DEV_WORD}]){re.escape(kw)}(?![\w{DEV_WORD}])", text, re.IGNORECASE)
            if m:
                out.append(Item(id=f"r-{c.key}-1", field=c.key, label=Label.UNCLEAR, value=m.group(0),
                                quote=Quote(text=m.group(0), start=m.start(), end=m.end()), source=Source.RULES,
                                reason="You always ask about this, and the client mentions it here. Confirm the details.",
                                verified=True))
                break
    return out


@lru_cache(maxsize=4)
def _compiled(graph_id: int, graph: DecisionGraph):  # graph_id keeps the cache keyed per graph instance
    return build_app(graph)


def analyze(text: str, project_type: str | None = None, graph: DecisionGraph | None = None) -> AnalyzeResponse:
    graph = graph or get_graph()
    # a per-request view (usual questions) is compiled fresh; the shared graphs stay cached
    app = build_app(graph) if hasattr(graph, "custom_for") else _compiled(id(graph), graph)
    s: State = app.invoke({"request": text, "forced_type": project_type, "timings": [], "warnings": []})
    ptype = graph.project_type(s["project_type"])
    meta = Meta(
        project_type=ptype.key,
        project_type_label=ptype.label,
        mode="ai" if s.get("provider") else "rules",
        ai_provider=s.get("provider"),
        graph_source=graph.source,
        stages=s.get("timings", []),
        pii_masked=len(s.get("pii_map", {})),
        injection_flagged=bool(s.get("injection")),
        rejected_quotes=len(s.get("ai_rejected", []) or []),
        warnings=s.get("warnings", []),
    )
    return AnalyzeResponse(
        request=s["request"], items=s["items"], questions=s["questions"], checklist=s["checklist"],
        brief=s["brief"], counts=s["counts"], meta=meta, conflicts=s.get("conflicts", []),
    )


def sanitize_quotes(items: list[Item], docs: list[str]) -> list[Item]:
    """Drop any quote that is not an exact span of the text it claims to come from (request or a reply)."""
    from .verify import quote_is_valid

    out = []
    for it in items:
        q = it.quote
        if q is not None and (q.doc >= len(docs) or not quote_is_valid(docs[q.doc], q)):
            it = it.model_copy(update={"quote": None, "verified": False})
        out.append(it)
    return out


def recompose(
    request: str,
    project_type: str,
    items: list[Item],
    graph: DecisionGraph | None = None,
    replies: list[str] | None = None,
    stage: str = "recompose",
) -> AnalyzeResponse:
    """Rebuild gaps, questions, checklist and brief after the user edits items in the UI."""
    from .rank import build_questions

    graph = graph or get_graph()
    replies = list(replies or [])
    t0 = time.perf_counter()
    clean: list[Item] = []
    for it in sanitize_quotes(items, [request, *replies]):
        if it.source.value == "user" and it.quote is None and it.label.value == "confirmed":
            # a user-confirmed detail without a quote is the user's own decision; keep it but mark it
            it = it.model_copy(update={"verified": True, "quote": None})
        clean.append(it)
    present = detect(resolve([i for i in clean if i.label.value != "missing"]), [request, *replies])
    full = find_gaps(present, graph, project_type)
    questions = build_questions(full, graph, project_type)
    confirmed = confirmed_only([i for i in full if i.quote is not None and i.source.value != "user"])
    confirmed += _user_confirmed(full)
    brief = compose_brief(confirmed, graph, project_type, request, questions, replies=replies)
    ptype = graph.project_type(project_type)
    meta = Meta(project_type=ptype.key, project_type_label=ptype.label, mode="rules", graph_source=graph.source,
                stages=[StageTiming(stage=stage, ms=round((time.perf_counter() - t0) * 1000, 2))])
    return AnalyzeResponse(request=request, items=full, questions=questions, checklist=build_checklist(full, graph, project_type),
                           brief=brief, counts=counts(full, graph, project_type), meta=meta, replies=replies,
                           conflicts=summarize(full, graph, project_type))


def _user_confirmed(items: list[Item]):
    """Details the user confirmed or typed in are allowed in the brief, always labelled as the user's input.

    This covers both a new detail with no quote and a quoted phrase the user resolved
    (for example picking one meaning of "simple"): the value is the user's decision, not the client's words.
    """
    from .models import ConfirmedItem, Quote

    out = []
    for it in items:
        if it.source.value == "user" and it.label.value == "confirmed" and it.value.strip():
            quote = it.quote or Quote(text="", start=0, end=0)
            out.append(ConfirmedItem(field=it.field, value=f"{it.value} (added by you)", quote=quote))
    return out
