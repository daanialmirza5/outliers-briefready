"""Vague-wording lexicon loader and matcher."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

DATA = Path(__file__).resolve().parent.parent / "data"


@dataclass(frozen=True)
class VagueGroup:
    name: str
    field: str
    reason: str
    could_mean: tuple[str, ...]


@dataclass(frozen=True)
class VagueHit:
    term: str
    start: int
    end: int
    group: VagueGroup


@dataclass(frozen=True)
class Lexicon:
    groups: dict[str, VagueGroup]
    term_group: dict[str, str]
    pattern: re.Pattern[str]

    def find(self, text: str) -> list[VagueHit]:
        hits = []
        for m in self.pattern.finditer(text):
            term = m.group(0)
            g = self.groups[self.term_group[term.casefold()]]
            hits.append(VagueHit(term=term, start=m.start(), end=m.end(), group=g))
        return hits


@lru_cache(maxsize=1)
def load_lexicon(path: Path | None = None) -> Lexicon:
    raw = yaml.safe_load((path or DATA / "lexicon.yaml").read_text(encoding="utf-8"))
    groups: dict[str, VagueGroup] = {}
    term_group: dict[str, str] = {}
    for name, g in raw["groups"].items():
        groups[name] = VagueGroup(name=name, field=g["field"], reason=g["reason"], could_mean=tuple(g["could_mean"]))
        for t in g["terms"]:
            term_group.setdefault(str(t).casefold(), name)
    terms = sorted(term_group, key=len, reverse=True)  # longest first wins at each position
    alt = "|".join(re.escape(t) for t in terms)
    pattern = re.compile(rf"(?<![\w])(?:{alt})(?![\w])", re.IGNORECASE)
    return Lexicon(groups=groups, term_group=term_group, pattern=pattern)
