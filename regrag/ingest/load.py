"""Load every document in the manifest: parse, chunk, embed and store it."""

import csv
import time
from pathlib import Path

from regrag.db import get_conn
from regrag.ingest.chunk import chunk_blocks
from regrag.ingest.parse import page_texts, parse_pdf
from regrag.models import count_tokens, embed_passages

MANIFEST = Path("corpus/manifest.csv")


def load_document(conn, doc: dict) -> int:
    blocks = parse_pdf(Path("corpus/pdfs") / doc["file_name"])
    chunks = chunk_blocks(blocks, count_tokens)
    # The section path goes into the embedding too, so a chunk "knows" which part it is from.
    vectors = embed_passages([f"{c.section_path}\n{c.content}" for c in chunks])

    # Delete first, so running this twice gives the same rows, not duplicates.
    # Deleting a document also deletes its pages and chunks (ON DELETE CASCADE).
    conn.execute("DELETE FROM documents WHERE id = %s", (doc["id"],))
    conn.execute(
        "INSERT INTO documents (id, title, source_url, issued_on, status, file_name)"
        " VALUES (%s, %s, %s, %s, %s, %s)",
        (doc["id"], doc["title"], doc["source_url"], doc["issued_on"], doc["status"],
         doc["file_name"]),
    )
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO pages (document_id, page, content) VALUES (%s, %s, %s)",
            [(doc["id"], page, text) for page, text in page_texts(blocks).items()],
        )
        cur.executemany(
            "INSERT INTO chunks (document_id, page_start, page_end, section_path, content,"
            " token_count, embedding) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            [
                (doc["id"], c.page_start, c.page_end, c.section_path, c.content,
                 c.token_count, str(v))
                for c, v in zip(chunks, vectors, strict=True)
            ],
        )
    return len(chunks)


def main() -> None:
    with MANIFEST.open() as f:
        docs = list(csv.DictReader(f))
    with get_conn() as conn:  # one transaction: all documents load, or none do
        for doc in docs:
            start = time.perf_counter()
            n = load_document(conn, doc)
            print(f"{doc['id']}: {n} chunks in {time.perf_counter() - start:.1f}s")


if __name__ == "__main__":
    main()
