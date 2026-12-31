"""Load naive fixed-size chunks into chunks_fixed, for the chunking experiment."""

import csv
from pathlib import Path

from regrag.db import get_conn
from regrag.ingest.chunk import chunk_fixed
from regrag.ingest.load import MANIFEST
from regrag.ingest.parse import parse_pdf
from regrag.models import count_tokens, embed_passages

# 500, not 512: the embedding model adds 2 special tokens and reads at most 512.
SIZE = 500


def main() -> None:
    with MANIFEST.open() as f:
        docs = list(csv.DictReader(f))
    with get_conn() as conn:
        conn.execute("DELETE FROM chunks_fixed")  # start clean, so reruns never duplicate
        for doc in docs:
            blocks = parse_pdf(Path("corpus/pdfs") / doc["file_name"])
            chunks = chunk_fixed(blocks, count_tokens, size=SIZE)
            vectors = embed_passages([c.content for c in chunks])
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO chunks_fixed (document_id, page_start, page_end, section_path,"
                    " content, token_count, embedding) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    [(doc["id"], c.page_start, c.page_end, c.section_path, c.content,
                      c.token_count, str(v)) for c, v in zip(chunks, vectors, strict=True)],
                )
            print(f"{doc['id']}: {len(chunks)} fixed chunks")


if __name__ == "__main__":
    main()