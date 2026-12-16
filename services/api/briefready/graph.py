"""Decision graph access.

``BundledGraph`` reads ``data/decision-graph.yaml``. ``Neo4jGraph`` (see
``neo4j_graph.py``) serves the same interface from Neo4j with a vector index.
``get_graph()`` picks Neo4j when it is configured and reachable, and falls back
to the bundled copy otherwise, so the user always gets a brief.
"""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Literal, Protocol

import yaml

from .embed import cosine, embed

log = logging.getLogger(__name__)
DATA = Path(__file__).resolve().parent.parent / "data"


@dataclass(frozen=True)
class Decision:
    key: str
    label: str
    why: str
    impact: int
    questions: dict[str, str]
    depends_on: tuple[str, ...] = ()
    blocks: tuple[str, ...] = ()
    deliverable: str | None = None
    synonyms: tuple[str, ...] = ()
    options: tuple[str, ...] = ()  # tap-to-answer choices for the client's answer form
    multi: bool = False  # the client may pick several options (pages, features)


@dataclass(frozen=True)
class ProjectType:
    key: str
    label: str
    keywords: tuple[str, ...]
    pack: str


@dataclass
class GraphData:
    types: dict[str, ProjectType]
    decisions: dict[str, Decision]
    packs: dict[str, list[str]]
    vectors: dict[str, list[float]] = field(default_factory=dict)


class DecisionGraph(Protocol):
    source: Literal["neo4j", "bundled"]

    def project_type(self, key: str) -> ProjectType: ...
    def all_types(self) -> list[ProjectType]: ...
    def pack(self, type_key: str) -> list[Decision]: ...
    def decision(self, key: str) -> Decision | None: ...
    def dependents(self, key: str, type_key: str) -> int: ...
    def match_decisions(self, phrase: str, type_key: str, k: int = 3) -> list[tuple[str, float]]: ...


def load_graph_data(path: Path | None = None) -> GraphData:
    raw = yaml.safe_load((path or DATA / "decision-graph.yaml").read_text(encoding="utf-8"))
    decisions = {
        k: Decision(
            key=k,
            label=v["label"],
            why=v["why"],
            impact=int(v["impact"]),
            questions=dict(v["questions"]),
            depends_on=tuple(v.get("depends_on", [])),
            blocks=tuple(v.get("blocks", [])),
            deliverable=v.get("deliverable"),
            synonyms=tuple(str(s) for s in v.get("synonyms", [])),
            options=tuple(str(o) for o in v.get("options", [])),
            multi=bool(v.get("multi", False)),
        )
        for k, v in raw["decisions"].items()
    }
    types = {
        k: ProjectType(key=k, label=v["label"], keywords=tuple(v.get("keywords", [])), pack=v["pack"])
        for k, v in raw["project_types"].items()
    }
    packs = {k: list(v) for k, v in raw["packs"].items()}
    for name, keys in packs.items():
        unknown = [k for k in keys if k not in decisions]
        if unknown:
            raise ValueError(f"pack {name} references unknown decisions {unknown}")
    vectors = {k: embed(" ".join([d.label, *d.synonyms])) for k, d in decisions.items()}
    return GraphData(types=types, decisions=decisions, packs=packs, vectors=vectors)


class BundledGraph:
    source: Literal["neo4j", "bundled"] = "bundled"

    def __init__(self, data: GraphData | None = None):
        self.data = data or load_graph_data()

    def project_type(self, key: str) -> ProjectType:
        return self.data.types.get(key) or self.data.types["general"]

    def all_types(self) -> list[ProjectType]:
        return list(self.data.types.values())

    def pack(self, type_key: str) -> list[Decision]:
        pack_name = self.project_type(type_key).pack
        return [self.data.decisions[k] for k in self.data.packs[pack_name]]

    def decision(self, key: str) -> Decision | None:
        return self.data.decisions.get(key)

    def dependents(self, key: str, type_key: str) -> int:
        return sum(1 for d in self.pack(type_key) if key in d.depends_on)

    def match_decisions(self, phrase: str, type_key: str, k: int = 3) -> list[tuple[str, float]]:
        q = embed(phrase)
        keys = [d.key for d in self.pack(type_key)]
        scored = sorted(((key, cosine(q, self.data.vectors[key])) for key in keys), key=lambda t: -t[1])
        return scored[:k]


# Mentions that name a feature or another kind of project, not the project itself:
# "web app" is not a mobile app, and an "admin dashboard" is part of a site or app.
_NOT_THE_PROJECT = {
    "mobile_app": re.compile(r"\bweb\s+app(?:lication)?s?\b"),
    "dashboard": re.compile(r"\b(?:admin|owner|seller|vendor)\s+dashboard\b|(?:एडमिन|ऐडमिन)\s+डैशबोर्ड"),
}
_NEG_BEFORE_EN = re.compile(r"\b(?:no|not|without|don'?t\s+(?:want|need)|do\s+not\s+(?:want|need))\s+(?:a\s+|an\s+|any\s+)?(?:\w+\s+)?$")
_WORD_L = "a-zऀ-ॣ०-ॿ"


def classify(text: str, graph: DecisionGraph) -> str:
    """Pick the project type with the strongest keyword evidence.

    Works for English, Hinglish and Devanagari. A mention that is negated ("no app, only a website",
    "ऐप नहीं चाहिए") or that names a feature ("admin dashboard") does not count.
    """
    from .indic import negated_after

    low = text.casefold()
    best, best_score = "general", 0.0
    for t in graph.all_types():
        skip = [(m.start(), m.end()) for m in _NOT_THE_PROJECT[t.key].finditer(low)] if t.key in _NOT_THE_PROJECT else []
        score = 0.0
        for i, kw in enumerate(t.keywords):
            weight = 2.5 if i == 0 else (1.5 if " " in kw else 1.0)  # first keyword is the type's main noun
            for m in re.finditer(rf"(?<![{_WORD_L}]){re.escape(kw.casefold())}(?![a-z])", low):
                if any(a <= m.start() < b for a, b in skip):
                    continue
                if _NEG_BEFORE_EN.search(low[max(0, m.start() - 24) : m.start()]) or negated_after(low, m.end()) is not None:
                    continue
                score += weight
        if score > best_score:
            best, best_score = t.key, score
    return best


class CustomGraph:
    """A per-request view of a graph with the user's own "usual questions" added to the packs.

    Nothing global changes: the view lives for one request. A usual question is a normal decision
    (ranked, mapped, asked) whose question text is the user's own words, in every tone.
    """

    def __init__(self, base: DecisionGraph, custom: list):
        self.base = base
        self.source = base.source
        self.custom = custom
        self._decisions = {
            c.key: Decision(
                key=c.key, label=c.label, why="One of your usual questions for this kind of project.", impact=c.impact,
                questions={"friendly": c.question, "formal": c.question, "hinglish": c.question},
                synonyms=tuple(c.keywords),
            )
            for c in custom
        }

    def project_type(self, key: str) -> ProjectType:
        return self.base.project_type(key)

    def all_types(self) -> list[ProjectType]:
        return self.base.all_types()

    def custom_for(self, type_key: str) -> list:
        return [c for c in self.custom if c.project_type in (type_key, "any")]

    def pack(self, type_key: str) -> list[Decision]:
        return list(self.base.pack(type_key)) + [self._decisions[c.key] for c in self.custom_for(type_key)]

    def decision(self, key: str) -> Decision | None:
        return self._decisions.get(key) or self.base.decision(key)

    def dependents(self, key: str, type_key: str) -> int:
        return self.base.dependents(key, type_key) if key not in self._decisions else 0

    def match_decisions(self, phrase: str, type_key: str, k: int = 3) -> list[tuple[str, float]]:
        return self.base.match_decisions(phrase, type_key, k)


def with_custom(base: DecisionGraph, custom: list | None) -> DecisionGraph:
    return CustomGraph(base, custom) if custom else base


@lru_cache(maxsize=1)
def _bundled() -> BundledGraph:
    return BundledGraph()


_neo4j_failed_at: float | None = None


def get_graph() -> DecisionGraph:
    """Neo4j if configured and healthy, otherwise the bundled graph."""
    global _neo4j_failed_at
    import time

    if os.getenv("NEO4J_URI") and os.getenv("NEO4J_PASSWORD"):
        if _neo4j_failed_at is None or time.time() - _neo4j_failed_at > 60:
            try:
                from .neo4j_graph import get_neo4j_graph

                return get_neo4j_graph()
            except Exception as exc:  # pragma: no cover - depends on network
                _neo4j_failed_at = time.time()
                log.warning("Neo4j unavailable, using bundled graph: %s", exc)
    return _bundled()
