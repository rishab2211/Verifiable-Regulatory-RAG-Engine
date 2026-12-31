"""Search by meaning: find the chunks whose 384 numbers are closest to the question's."""

from dataclasses import dataclass

from psycopg import sql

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


def search_vector(conn, query: str, k: int, table: str = "chunks") -> list[Hit]:
    query_vector = str(embed_query(query))
    statement = sql.SQL("""
        SELECT id, document_id, page_start, page_end, section_path, content,
               1 - (embedding <=> %(q)s::vector) AS similarity
        FROM {table}
        ORDER BY embedding <=> %(q)s::vector
        LIMIT %(k)s
    """).format(table=sql.Identifier(table))  # quoted safely: never pasted in as raw SQL
    rows = conn.execute(statement, {"q": query_vector, "k": k}).fetchall()
    return [Hit(*row) for row in rows]