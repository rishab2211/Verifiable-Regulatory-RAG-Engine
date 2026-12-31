"""Rerank with a cross-encoder: it reads the question and a chunk together and scores the pair."""

from dataclasses import replace
from functools import cache

from regrag.retrieval.vector import Hit

RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"


@cache
def _model():
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    return TextCrossEncoder(RERANK_MODEL)


def rerank(query: str, hits: list[Hit], top_n: int = 5) -> list[Hit]:
    if not hits:
        return []
    # One batch for all pairs: much faster than scoring one chunk at a time.
    texts = [f"{h.section_path}\n{h.content}" for h in hits]
    scores = list(_model().rerank(query, texts))
    scored = [replace(h, score=float(s)) for h, s in zip(hits, scores, strict=True)]
    return sorted(scored, key=lambda h: h.score, reverse=True)[:top_n]
