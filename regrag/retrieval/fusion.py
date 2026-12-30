"""Reciprocal rank fusion: merge ranked lists using only each item's position."""

from dataclasses import replace

from regrag.retrieval.vector import Hit


def rrf(result_lists: list[list[Hit]], k: int = 60) -> list[Hit]:
    scores: dict[int, float] = {}
    hits: dict[int, Hit] = {}
    for results in result_lists:
        for rank, h in enumerate(results, start=1):
            # 1st place adds 1/61, 2nd adds 1/62, ... A chunk near the top of
            # both lists collects two shares and rises above one that is in only one.
            scores[h.chunk_id] = scores.get(h.chunk_id, 0.0) + 1 / (k + rank)
            hits.setdefault(h.chunk_id, h)
    ranked = sorted(scores, key=lambda cid: scores[cid], reverse=True)
    return [replace(hits[cid], score=scores[cid]) for cid in ranked]
