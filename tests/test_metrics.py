from evals.metrics import recall_at_k, reciprocal_rank
from regrag.retrieval.vector import Hit


def hit(doc: str, start: int, end: int | None = None) -> Hit:
    return Hit(0, doc, start, end or start, "", "", 0.0)


GOLD = [{"document_id": "irac", "page": 12}]
# The right page is third.
HITS = [hit("irac", 5), hit("credit-facilities", 12), hit("irac", 11, 12), hit("irac", 30)]


def test_gold_at_rank_three():
    assert reciprocal_rank(HITS, GOLD) == 1 / 3
    assert recall_at_k(HITS, GOLD, k=5) == 1.0
    assert recall_at_k(HITS, GOLD, k=1) == 0.0


def test_same_page_in_another_document_does_not_count():
    assert recall_at_k([hit("credit-facilities", 12)], GOLD, k=5) == 0.0


def test_no_match_scores_zero():
    assert reciprocal_rank([hit("irac", 1)], GOLD) == 0.0
    assert recall_at_k([], GOLD, k=5) == 0.0
