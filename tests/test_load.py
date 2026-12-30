from regrag.db import get_conn


def counts():
    with get_conn() as conn:
        return [
            conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
            for t in ("documents", "pages", "chunks")
        ]


def test_corpus_is_loaded():
    documents, pages, chunks = counts()
    assert documents == 3
    assert pages == 116
    assert chunks > 100


def test_every_chunk_has_a_real_page_and_section():
    with get_conn() as conn:
        bad = conn.execute(
            "SELECT count(*) FROM chunks c LEFT JOIN pages p"
            " ON p.document_id = c.document_id AND p.page = c.page_start"
            " WHERE p.page IS NULL OR c.section_path = ''"
        ).fetchone()[0]
    assert bad == 0
