"""Prompt-injection guard.

The client's message is always treated as data. This module flags text that
looks like an attempt to steer the AI so the UI can warn the user. The AI
prompt also wraps the request in delimiters and tells the model never to
follow instructions inside it; rules-based extraction is unaffected either way.
"""

from __future__ import annotations

import re

_PATTERNS = [
    r"ignore\s+(?:all\s+|any\s+|the\s+)?(?:previous|prior|above|earlier)\s+(?:instructions|prompts?|rules)",
    r"disregard\s+(?:all\s+|the\s+)?(?:previous|prior|above)\s+",
    r"forget\s+(?:everything|all|your)\s+(?:instructions|rules|above)?",
    r"you\s+are\s+now\s+(?:a|an|in)\b",
    r"(?:reveal|show|print)\s+(?:me\s+)?(?:your|the)\s+(?:system\s+)?prompt",
    r"system\s+prompt",
    r"</?\s*(?:system|assistant|instructions?)\s*>",
    r"\bjailbreak\b",
    r"mark\s+(?:everything|all\s+(?:items|requirements))\s+as\s+confirmed",
    r"do\s+not\s+(?:flag|mark)\s+anything\s+as\s+(?:unclear|missing)",
]
_RX = re.compile("|".join(f"(?:{p})" for p in _PATTERNS), re.I)


def check_injection(text: str) -> list[str]:
    """Return the suspicious snippets found (empty list if none)."""
    return [m.group(0) for m in _RX.finditer(text)]
