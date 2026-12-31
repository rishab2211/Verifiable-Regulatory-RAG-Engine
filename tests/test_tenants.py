import psycopg
import pytest

from regrag.config import settings
from regrag.db import get_conn
from regrag.models import embed_passages
from regrag.retrieval.keyword import search_keyword
from regrag.retrieval.vector import search_vector

SECRET = "Acme internal policy: the zebra-falcon lending limit is 7 crore."


def test_other_tenant_sees_none_of_demos_chunks():
    with get_conn("acme") as conn:
        assert conn.execute("SELECT count(*) FROM chunks").fetchone()[0] == 0
        assert search_vector(conn, "doubtful asset provision", k=5) == []
        assert search_keyword(conn, "doubtful asset provision", k=5) == []


def test_no_tenant_set_sees_nothing():
    with psycopg.connect(settings.database_url) as conn:  # no tenant on purpose
        assert conn.execute("SELECT count(*) FROM chunks").fetchone()[0] == 0


def test_tenant_cannot_write_rows_for_another_tenant():
    with get_conn("demo") as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute(
                "INSERT INTO documents (id, title, source_url, issued_on, status, file_name,"
                " tenant_id) VALUES ('x', 'x', 'x', '2026-01-01', 'current', 'x', 'acme')"
            )


def test_acme_document_is_invisible_to_demo():
    vector = str(embed_passages([SECRET])[0])
    with get_conn("acme") as conn:  # saved when this block ends
        conn.execute(
            "INSERT INTO documents (id, title, source_url, issued_on, status, file_name)"
            " VALUES ('acme-secret', 'Acme policy', 'none', '2026-12-01', 'current', 'none')"
        )
        conn.execute(
            "INSERT INTO chunks (document_id, page_start, page_end, section_path, content,"
            " token_count, embedding) VALUES ('acme-secret', 1, 1, 'Policy', %s, 20, %s)",
            (SECRET, vector),
        )
    try:
        with get_conn("demo") as conn:
            hits = search_keyword(conn, "zebra-falcon lending limit", k=5)
            hits += search_vector(conn, SECRET, k=5)
            assert all(h.document_id != "acme-secret" for h in hits)
        with get_conn("acme") as conn:
            hits = search_keyword(conn, "zebra-falcon lending limit", k=5)
            assert [h.document_id for h in hits] == ["acme-secret"]
    finally:
        with get_conn("acme") as conn:  # clean up, even if an assert failed
            conn.execute("DELETE FROM documents WHERE id = 'acme-secret'")