"""Brief composer with the assumption firewall (stage 8).

``compose_brief`` takes only ``ConfirmedItem`` objects. Any field without a
confirmed item prints "To be confirmed". Unclear wording and missing decisions
can appear in the brief only as open questions, never as facts.
"""

from __future__ import annotations

from .gaps import decision_status
from .graph import DecisionGraph
from .models import Brief, BriefSection, ChecklistItem, ConfirmedItem, Counts, Item, Label, Question

TBC = "To be confirmed"

SECTIONS: list[tuple[str, str, list[str]]] = [
    ("overview", "Project overview", ["audience", "goal", "brand_name"]),
    ("scope", "Scope & features", ["scope", "pages", "features", "cms", "platform", "backend_admin", "offline_mode",
                                   "channels", "posting_frequency", "content_specs", "data_sources", "kpis",
                                   "refresh_frequency", "dashboard_access", "logo_variants", "brand_applications"]),
    ("content", "Content & design", ["content", "design_style", "colour_palette", "brand_voice", "references"]),
    ("timeline", "Timeline", ["deadline", "contract_term"]),
    ("budget", "Budget", ["budget"]),
    ("delivery", "Delivery & launch", ["deliverables_format", "usage_rights", "store_publishing", "domain_hosting", "seo",
                                       "maintenance"]),
    ("process", "Approvals & revisions", ["approver", "approval_turnaround", "revisions"]),
]


def confirmed_only(items: list[Item]) -> list[ConfirmedItem]:
    """The firewall gate: everything else is dropped here."""
    out = []
    for it in items:
        if it.label is Label.CONFIRMED and it.verified and it.quote is not None and it.value.strip():
            out.append(ConfirmedItem.from_item(it))
    return out


def compose_brief(
    confirmed: list[ConfirmedItem],
    graph: DecisionGraph,
    type_key: str,
    request: str,
    questions: list[Question] | None = None,
    tone: str = "friendly",
    replies: list[str] | None = None,
) -> Brief:
    for c in confirmed:  # defence in depth: refuse anything that is not a ConfirmedItem
        if not isinstance(c, ConfirmedItem):
            raise TypeError("compose_brief only accepts ConfirmedItem")

    by_field: dict[str, list[str]] = {}
    for c in confirmed:
        vals = by_field.setdefault(c.field, [])
        if c.value not in vals:
            vals.append(c.value)

    ptype = graph.project_type(type_key)
    pack = {d.key for d in graph.pack(type_key)}
    audience = by_field.get("audience", [None])[0]
    title = f"{ptype.label} for {audience}" if audience else f"{ptype.label} project"

    sections: list[BriefSection] = []
    # the freelancer's own usual questions ("u-..." keys) get their own section
    usual = [d.key for d in graph.pack(type_key) if d.key.startswith("u-")]
    for key, sec_title, fields in [*SECTIONS, ("usual", "Your usual questions", usual)]:
        lines: list[str] = []
        all_confirmed = True
        if key == "overview":
            lines.append(f"Project type: {ptype.label}")
        for f in fields:
            d = graph.decision(f)
            label = d.label if d else f.replace("_", " ").title()
            if f in by_field:
                lines.append(f"{label}: {'; '.join(by_field[f])}")
            elif f in pack:
                lines.append(f"{label}: {TBC}")
                all_confirmed = False
        if lines:
            sections.append(BriefSection(key=key, title=sec_title, lines=lines, confirmed=all_confirmed))

    md = [f"# Project brief: {title}", ""]
    md.append("_Only details the client actually stated are filled in. Everything else is marked “To be confirmed”._")
    md.append("")
    for s in sections:
        md.append(f"## {s.title}")
        md.extend(f"- {line}" for line in s.lines)
        md.append("")
    if questions:
        md.append("## Questions for the client")
        md.extend(f"{n}. {q.text.get(tone) or q.text['friendly']}" for n, q in enumerate(questions, 1))
        md.append("")
    md.append("## Original request")
    md.extend(_blockquote(request))
    for n, reply in enumerate(replies or [], 1):
        md.append("")
        md.append(f"## Client reply {n}")
        md.extend(_blockquote(reply))
    return Brief(title=title, sections=sections, markdown="\n".join(md).rstrip() + "\n")


def _blockquote(text: str) -> list[str]:
    return ["> " + line if line.strip() else ">" for line in text.splitlines()]


def build_checklist(items: list[Item], graph: DecisionGraph, type_key: str) -> list[ChecklistItem]:
    status = decision_status([i for i in items if i.label is not Label.MISSING])
    out: list[ChecklistItem] = []
    seen: set[str] = set()
    for it in items:
        if it.label is not Label.CONFIRMED or not it.verified:
            continue
        if it.field == "features" and not it.value.startswith(("Not needed", "Later phase")):
            text = f"Build: {it.value}"
        elif it.field == "scope":
            text = f"Deliver: {it.value}"
        else:
            continue
        if text.casefold() not in seen:
            seen.add(text.casefold())
            out.append(ChecklistItem(id=f"c-{len(out) + 1}", text=text, status="confirmed", field=it.field))
    for d in graph.pack(type_key):
        if not d.deliverable:
            continue
        st = "confirmed" if status.get(d.key) is Label.CONFIRMED else "needs_confirmation"
        out.append(ChecklistItem(id=f"c-{len(out) + 1}", text=d.deliverable, status=st, field=d.key))
    return out


def counts(items: list[Item], graph: DecisionGraph, type_key: str) -> Counts:
    status = decision_status([i for i in items if i.label is not Label.MISSING])
    pack = graph.pack(type_key)
    total = sum(d.impact for d in pack) or 1
    got = sum(d.impact * (1.0 if status.get(d.key) is Label.CONFIRMED else 0.4 if status.get(d.key) is Label.UNCLEAR else 0.0) for d in pack)
    return Counts(
        confirmed=sum(1 for i in items if i.label is Label.CONFIRMED),
        unclear=sum(1 for i in items if i.label is Label.UNCLEAR),
        missing=sum(1 for i in items if i.label is Label.MISSING),
        readiness=round(100 * got / total),
    )
