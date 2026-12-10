"""Deterministic hashing embeddings.

Used for GraphRAG matching when no embedding API key is configured. The same
function runs when seeding Neo4j and at query time, so vectors are comparable.
Word unigrams, bigrams and character trigrams are hashed into a fixed-size,
L2-normalised vector.
"""

from __future__ import annotations

import hashlib
import math
import re

DIM = 256
_WORD = re.compile(r"[a-z0-9ऀ-ॿ]+")


def _h(token: str) -> tuple[int, float]:
    d = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
    n = int.from_bytes(d, "little")
    return n % DIM, (1.0 if (n >> 63) & 1 else -1.0)


def embed(text: str) -> list[float]:
    words = _WORD.findall(text.casefold())
    vec = [0.0] * DIM
    feats: list[tuple[str, float]] = [(f"w:{w}", 1.0) for w in words]
    feats += [(f"b:{a}_{b}", 1.5) for a, b in zip(words, words[1:], strict=False)]
    for w in words:
        padded = f"#{w}#"
        feats += [(f"c:{padded[i:i + 3]}", 0.35) for i in range(len(padded) - 2)]
    for tok, weight in feats:
        i, sign = _h(tok)
        vec[i] += sign * weight
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))
