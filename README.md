# Verifiable Regulatory RAG Engine

A question-answering system for Reserve Bank of India (RBI) Master Directions. The goal is for every answer to cite the page it came from, and for each citation to be checked against the full text of that page.

**Status: work in progress.** I am building this to learn how retrieval-augmented generation (RAG) works. It cannot answer questions yet.

| Part | State |
| --- | --- |
| Parse PDFs into headings, text and tables, with page numbers | Done |
| Postgres schema for documents, pages and searchable chunks | Done |
| Split documents into chunks and load them into the database | Planned |
| Vector and keyword search | Planned |
| Answers with citations | Planned |
| Check citations against the page text | Planned |

## Setup

You need [uv](https://docs.astral.sh/uv/) and Docker.

```bash
uv sync
cp .env.example .env
docker compose up -d --wait
uv run pytest
```

The database tests need the Postgres container running. It listens on port 5433. `LLM_API_KEY` can stay empty, because nothing calls a language model yet.

## Documents

The corpus is three RBI Directions for non-banking financial companies (NBFCs), 116 pages in total. Titles, dates and source links are in [corpus/manifest.csv](corpus/manifest.csv).

The parsed text is included in `corpus/parsed/`. The PDFs are not. To parse them yourself:

1. Download each PDF from its link in the manifest and save it in `corpus/pdfs/` under the listed `file_name`.
2. Delete the matching JSON file in `corpus/parsed/`. Otherwise the saved result is reused.
3. Run `uv run python -m regrag.ingest.parse`.

## Known limitations

- Tables that cross a page break are split, and the second half loses its header row.
- Merged table cells are repeated, which makes some tables very long.
- Tables of contents are still included in the parsed text.

[decisions.md](decisions.md) explains the design choices and lists these problems in more detail.

## Source and disclaimer

The documents are published by the [Reserve Bank of India](https://www.rbi.org.in). This project is not affiliated with RBI. The parsed text may contain errors, so rely on the official documents. Nothing here is legal advice.
