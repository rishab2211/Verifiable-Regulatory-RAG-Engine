"""Search by meaning: find the chunks whose 384 numbers are closest to the question's."""

from dataclasses import dataclass

from regrag.models import embed_query


@dataclass
class Hit:
    chunk_id: int
    document_id: str
    page_start: int
    page_end: int
    section_path: str
    content: str
    score: float  # higher is better


def search_vector(conn, query: str, k: int) -> list[Hit]:
    query_vector = str(embed_query(query))
    rows = conn.execute(
        """
        SELECT id, document_id, page_start, page_end, section_path, content,
               1 - (embedding <=> %(q)s::vector) AS similarity
        FROM chunks
        ORDER BY embedding <=> %(q)s::vector
        LIMIT %(k)s
        """,
        {"q": query_vector, "k": k},
    ).fetchall()
    return [Hit(*row) for row in rows]
