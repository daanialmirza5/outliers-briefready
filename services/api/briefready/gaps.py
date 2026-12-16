"""Label consolidation and gap analysis (stage 5 and 6).

A decision required by the project's pack is:
- confirmed  if at least one verified Confirmed item covers it
- unclear    if only Unclear items cover it
- missing    if nothing in the request covers it (a new MISSING item is created)
"""

from __future__ import annotations

from .graph import DecisionGraph
from .models import Item, Label


def decision_status(items: list[Item]) -> dict[str, Label]:
    status: dict[str, Label] = {}
    for it in items:
        if it.label is Label.CONFIRMED and it.verified:
            status[it.field] = Label.CONFIRMED
        elif it.label is Label.UNCLEAR and status.get(it.field) is not Label.CONFIRMED:
            status[it.field] = Label.UNCLEAR
    return status


def annotate(items: list[Item], graph: DecisionGraph) -> list[Item]:
    """Attach the decision's display label and impact to every item."""
    out = []
    for it in items:
        d = graph.decision(it.field)
        if d is None:
            out.append(it)
            continue
        out.append(it.model_copy(update={"field_label": d.label, "impact": d.impact}))
    return out


def find_gaps(items: list[Item], graph: DecisionGraph, type_key: str) -> list[Item]:
    """Return the items plus one MISSING item per required decision with no coverage.

    Decisions that belong to one domain pack only (posting frequency, data sources...) are dropped
    outside that pack: "link my Instagram" on a website is not a social-media platform decision.
    """
    from .domain import PACK_ONLY

    in_pack = {d.key for d in graph.pack(type_key)}
    present = [i for i in items if i.label is not Label.MISSING and not (i.field in PACK_ONLY and i.field not in in_pack)]
    status = decision_status(present)
    missing = []
    for d in graph.pack(type_key):
        if d.key in status:
            continue
        missing.append(
            Item(
                id=f"m-{d.key}",
                field=d.key,
                field_label=d.label,
                label=Label.MISSING,
                value="",
                quote=None,
                reason=d.why,
                verified=False,
                impact=d.impact,
            )
        )
    return annotate(present, graph) + missing
