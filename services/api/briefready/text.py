"""Text helpers that keep a mapping back to original character offsets."""

from __future__ import annotations

import html
import re
import unicodedata

_QUOTE_MAP = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"})

CLAUSE_BREAK = re.compile(r"[.!?;\n]|,(?=\s)|\s[-–—]\s")
MAX_QUOTE = 140


# Only real HTML tags count, so "budget < 50k" or "<home, menu>" in a message is left alone.
_BLOCK = r"address|article|blockquote|body|br|div|dd|dl|dt|footer|h[1-6]|head|header|hr|html|li|main|ol|p|section|table|tbody|td|th|thead|tr|ul"
_INLINE = r"a|abbr|b|center|code|em|font|i|img|link|mark|meta|s|small|span|strong|sub|sup|title|u"
_HIDDEN = re.compile(r"<(script|style|title)\b[^<>]*>.*?</\1\s*>|<!--.*?-->|<!doctype[^<>]*>", re.I | re.S)
_BLOCK_TAG = re.compile(rf"</?(?:{_BLOCK})(?:\s[^<>]*)?/?>", re.I)
_INLINE_TAG = re.compile(rf"</?(?:{_INLINE})(?:\s[^<>]*)?/?>", re.I)


def strip_html(text: str) -> str:
    """Keep the visible text of pasted HTML (an email's source, a web page). Plain messages are returned unchanged."""
    if not (_HIDDEN.search(text) or _BLOCK_TAG.search(text) or _INLINE_TAG.search(text)):
        return text
    text = _HIDDEN.sub("\n", text)
    text = _INLINE_TAG.sub("", _BLOCK_TAG.sub("\n", text))
    lines = (line.strip() for line in html.unescape(text).split("\n"))
    return "\n".join(line for line in lines if line)


def clean_input(text: str) -> str:
    """Normalise unicode and line endings, and drop HTML markup, without changing visible meaning."""
    text = strip_html(text.replace("\r\n", "\n").replace("\r", "\n"))
    text = unicodedata.normalize("NFC", text)
    text = text.replace(" ", " ").replace("​", "")
    return text.strip()


def normalize_with_map(text: str) -> tuple[str, list[int]]:
    """Casefold, unify quotes/dashes, collapse whitespace.

    Returns the normalised string and, for every character in it, the index of
    the original character it came from.
    """
    out: list[str] = []
    idx: list[int] = []
    prev_space = True
    for i, ch in enumerate(text):
        c = ch.translate(_QUOTE_MAP).casefold()
        if c.isspace():
            if prev_space:
                continue
            out.append(" ")
            idx.append(i)
            prev_space = True
            continue
        for sub in c:  # casefold can expand (ß -> ss)
            out.append(sub)
            idx.append(i)
        prev_space = False
    while out and out[-1] == " ":
        out.pop()
        idx.pop()
    return "".join(out), idx


def normalize(text: str) -> str:
    return normalize_with_map(text)[0]


def snap_to_words(text: str, start: int, end: int) -> tuple[int, int]:
    """Grow a span so it does not cut a word in half, then trim spaces/punctuation."""
    while start > 0 and text[start - 1].isalnum():
        start -= 1
    while end < len(text) and text[end].isalnum():
        end += 1
    while start < end and (text[start].isspace() or text[start] in ",;:-"):
        start += 1
    while end > start and (text[end - 1].isspace() or text[end - 1] in ",;:-"):
        end -= 1
    return start, end


def clause_span(text: str, start: int, end: int) -> tuple[int, int]:
    """Expand a match to its surrounding clause, capped at MAX_QUOTE characters."""
    left = 0
    for m in CLAUSE_BREAK.finditer(text, 0, start):
        left = m.end()
    m = CLAUSE_BREAK.search(text, end)
    right = m.start() if m else len(text)
    left, right = snap_to_words(text, left, right)
    if right - left > MAX_QUOTE:
        pad = max(0, (MAX_QUOTE - (end - start)) // 2)
        left, right = snap_to_words(text, max(left, start - pad), min(right, end + pad))
    if left > start or right < end:  # never lose the match itself
        left, right = min(left, start), max(right, end)
    return left, right


def sentences(text: str) -> list[tuple[int, int]]:
    """Sentence spans (start, end) using a light regex splitter."""
    spans: list[tuple[int, int]] = []
    pos = 0
    for m in re.finditer(r"[.!?]+(?=\s|$)|\n+", text):
        s, e = snap_to_words(text, pos, m.start() if text[m.start()] == "\n" else m.end())
        if e > s:
            spans.append((s, e))
        pos = m.end()
    s, e = snap_to_words(text, pos, len(text))
    if e > s:
        spans.append((s, e))
    return spans
