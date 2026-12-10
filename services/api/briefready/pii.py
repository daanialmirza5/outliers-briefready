"""Personal-data masking before any AI call.

Presidio-style recognisers written as regexes (full Presidio needs a spaCy NER
model that is too large for a serverless function). The original request is
never sent to an AI provider; only the masked copy is. Placeholders are mapped
back when AI quotes are verified.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

RECOGNISERS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("UPI", re.compile(r"\b[\w.-]{2,}@(?:ok\w+|ybl|ibl|axl|paytm|upi|apl|yapl|fbl|pz|icici|sbi|hdfcbank|axisbank)\b", re.I)),
    ("URL", re.compile(r"\bhttps?://\S+|\bwww\.\S+", re.I)),
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,19}\b")),
    ("AADHAAR", re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b")),
    ("PHONE", re.compile(r"(?<!\w)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\w)|(?<!\w)\+\d{1,3}[\s-]?\d{6,12}(?!\w)")),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
    ("IFSC", re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")),
]


@dataclass
class Masked:
    text: str
    mapping: dict[str, str] = field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.mapping)


def mask(text: str) -> Masked:
    mapping: dict[str, str] = {}
    counters: dict[str, int] = {}
    out = text
    for kind, rx in RECOGNISERS:  # UPI before URL/EMAIL? EMAIL first keeps a@b.com as email
        def repl(m: re.Match[str], kind: str = kind) -> str:
            val = m.group(0)
            if val.startswith("[") and val.endswith("]"):
                return val
            counters[kind] = counters.get(kind, 0) + 1
            ph = f"[{kind}_{counters[kind]}]"
            mapping[ph] = val
            return ph

        out = rx.sub(repl, out)
    return Masked(text=out, mapping=mapping)


def unmask(text: str, mapping: dict[str, str]) -> str:
    for ph, val in mapping.items():
        text = text.replace(ph, val)
    return text
