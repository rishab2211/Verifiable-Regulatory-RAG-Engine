from regrag.db import get_conn
from regrag.retrieval.vector import search_vector

QUESTION = "What provision is needed for a loan that has been doubtful for two years?"


def test_returns_k_hits_best_first():
    with get_conn() as conn:
        hits = search_vector(conn, QUESTION, k=5)
    assert len(hits) == 5
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)


def test_finds_the_doubtful_assets_table():
    with get_conn() as conn:
        hits = search_vector(conn, QUESTION, k=5)
    assert ("irac", 12) in [(h.document_id, h.page_start) for h in hits]
