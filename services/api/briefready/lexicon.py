"""Vague-wording lexicon loader and matcher."""

from __future__ import annotations

import re
import unicodedata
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
            name = self.term_group.get(_key(term))
            if name is None:  # spelling variant the key normalisation did not cover
                continue
            hits.append(VagueHit(term=term, start=m.start(), end=m.end(), group=self.groups[name]))
        return hits


def _key(term: str) -> str:
    """Lookup key: case-folded, nukta dropped, both nasal marks as one (ज़्यादा = ज्यादा, आएँ = आएं)."""
    return unicodedata.normalize("NFC", term).casefold().replace("़", "").replace("ँ", "ं")


@lru_cache(maxsize=1)
def load_lexicon(path: Path | None = None) -> Lexicon:
    from .indic import DEV_CHAR, DEV_WORD, _w

    raw = yaml.safe_load((path or DATA / "lexicon.yaml").read_text(encoding="utf-8"))
    groups: dict[str, VagueGroup] = {}
    term_group: dict[str, str] = {}
    for name, g in raw["groups"].items():
        groups[name] = VagueGroup(name=name, field=g["field"], reason=g["reason"], could_mean=tuple(g["could_mean"]))
        for t in g["terms"]:
            term_group.setdefault(_key(str(t)), name)
    terms = sorted(term_group, key=len, reverse=True)  # longest first wins at each position
    alt = "|".join(_w(t) if DEV_CHAR.search(t) else re.escape(t) for t in terms)
    # Devanagari vowel signs are not \w in Python, so the boundaries name the script explicitly
    pattern = re.compile(rf"(?<![\w{DEV_WORD}])(?:{alt})(?![\w{DEV_WORD}])", re.IGNORECASE)
    return Lexicon(groups=groups, term_group=term_group, pattern=pattern)
