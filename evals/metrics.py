"""Retrieval scores. A hit counts if it is from the right document and covers a gold page."""

from regrag.retrieval.vector import Hit


def covers(hit: Hit, gold: list[dict]) -> bool:
    return any(
        hit.document_id == g["document_id"] and hit.page_start <= g["page"] <= hit.page_end
        for g in gold
    )


def recall_at_k(hits: list[Hit], gold: list[dict], k: int) -> float:
    """1.0 if any of the first k hits is on a gold page, else 0.0."""
    return 1.0 if any(covers(h, gold) for h in hits[:k]) else 0.0


def reciprocal_rank(hits: list[Hit], gold: list[dict]) -> float:
    """1 / position of the first right hit: 1st -> 1.0, 2nd -> 0.5, 3rd -> 0.33, none -> 0."""
    for position, h in enumerate(hits, start=1):
        if covers(h, gold):
            return 1 / position
    return 0.0
