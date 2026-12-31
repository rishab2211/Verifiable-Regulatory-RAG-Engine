"""Search by words, where rare words count more than common ones."""

from psycopg import sql

from regrag.retrieval.vector import Hit

# Postgres' own ts_rank_cd treats every word the same, so "paragraph" and "require"
# outvoted "36d". Instead each matching question word adds its IDF, ln(chunks / chunks
# with the word): "36d" (in 2 of 198 chunks) adds 4.6, "nbfc" (in 135) adds 0.4.
# This is the core idea of BM25, without its extra terms for word count and length.


def search_keyword(conn, query: str, k: int, table: str = "chunks") -> list[Hit]:
    statement = sql.SQL("""
        WITH total AS (SELECT count(*)::float AS n FROM {table}),
        words AS (
            -- The question's words, stemmed, without stop words ("what", "the").
            SELECT DISTINCT lexeme
            FROM unnest(tsvector_to_array(to_tsvector('english', %(query)s))) AS lexeme
        ),
        weighted AS (
            SELECT w.lexeme, ln(total.n / count(c.id)) AS idf
            FROM words w CROSS JOIN total
            JOIN {table} c ON c.tsv @@ w.lexeme::tsquery
            GROUP BY w.lexeme, total.n
        )
        SELECT c.id, c.document_id, c.page_start, c.page_end, c.section_path, c.content,
               sum(w.idf) AS score
        FROM {table} c JOIN weighted w ON c.tsv @@ w.lexeme::tsquery
        GROUP BY c.id
        ORDER BY score DESC, c.id
        LIMIT %(k)s
    """).format(table=sql.Identifier(table))
    rows = conn.execute(statement, {"query": query, "k": k}).fetchall()
    return [Hit(*row) for row in rows]