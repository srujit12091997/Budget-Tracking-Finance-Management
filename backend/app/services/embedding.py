import hashlib
import math
from typing import Iterable

from app.core.config import settings


def embed_text(text: str, dim: int | None = None) -> list[float]:
    # Deterministic hash-based embedding to keep local MVP dependency-free.
    dim = dim or settings.embedding_dim
    vec = [0.0] * dim
    tokens = [t for t in text.lower().split() if t]
    if not tokens:
        return vec

    for tok in tokens:
        digest = hashlib.sha256(tok.encode("utf-8")).digest()
        for i in range(dim):
            vec[i] += (digest[i % len(digest)] / 255.0) - 0.5

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine_similarity(a: Iterable[float], b: Iterable[float]) -> float:
    a_list = list(a)
    b_list = list(b)
    if len(a_list) != len(b_list) or not a_list:
        return 0.0
    dot = sum(x * y for x, y in zip(a_list, b_list))
    a_norm = math.sqrt(sum(x * x for x in a_list)) or 1.0
    b_norm = math.sqrt(sum(y * y for y in b_list)) or 1.0
    return dot / (a_norm * b_norm)
