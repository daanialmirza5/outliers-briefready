"""Quote verifier: every quote must really exist in the client's request.

Order of checks:
1. exact substring
2. normalised match (case, quotes, whitespace), mapped back to original offsets
3. fuzzy re-anchoring with RapidFuzz (score >= 95 and similar length)
Anything else is rejected, so an invented quote can never be shown.
"""

from __future__ import annotations

from rapidfuzz import fuzz

from .models import Quote
from .text import normalize, normalize_with_map, snap_to_words

FUZZY_MIN = 95.0


def verify_quote(original: str, candidate: str) -> Quote | None:
    cand = candidate.strip().strip('"').strip("'").strip()
    if len(cand) < 2:
        return None

    i = original.find(cand)
    if i >= 0:
        return Quote(text=cand, start=i, end=i + len(cand))

    norm_orig, idx = normalize_with_map(original)
    norm_cand = normalize(cand)
    if not norm_cand:
        return None

    j = norm_orig.find(norm_cand)
    if j >= 0:
        return _from_norm(original, idx, j, j + len(norm_cand))

    if len(norm_cand) < 8:  # fuzzy matching short strings is unreliable
        return None
    al = fuzz.partial_ratio_alignment(norm_cand, norm_orig)
    if al is None or al.score < FUZZY_MIN:
        return None
    span = al.dest_end - al.dest_start
    if not (0.75 * len(norm_cand) <= span <= 1.25 * len(norm_cand)):
        return None
    return _from_norm(original, idx, al.dest_start, al.dest_end)


def _from_norm(original: str, idx: list[int], ns: int, ne: int) -> Quote | None:
    if ne <= ns or ns >= len(idx):
        return None
    start = idx[ns]
    end = idx[min(ne, len(idx)) - 1] + 1
    start, end = snap_to_words(original, start, end)
    if end <= start:
        return None
    return Quote(text=original[start:end], start=start, end=end)


def quote_is_valid(original: str, quote: Quote) -> bool:
    """Cheap invariant check used by tests and the API boundary."""
    return 0 <= quote.start < quote.end <= len(original) and original[quote.start : quote.end] == quote.text
