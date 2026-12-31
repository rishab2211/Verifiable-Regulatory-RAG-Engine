import psycopg
import pytest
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




def test_search_can_use_the_fixed_chunks_table():
    with get_conn() as conn:
        hits = search_vector(conn, QUESTION, k=5, table="chunks_fixed")
    assert len(hits) == 5


def test_malicious_table_name_is_not_run_as_sql():
    with get_conn() as conn:
        with pytest.raises(psycopg.errors.UndefinedTable):
            search_vector(conn, QUESTION, k=5, table="chunks; DROP TABLE chunks")
    with get_conn() as conn:  # chunks must still exist
        assert conn.execute("SELECT count(*) FROM chunks").fetchone()[0] > 0