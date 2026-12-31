# Verifiable Regulatory RAG Engine

Ask questions about RBI Master Directions for NBFCs and get answers where every quote is checked, by plain code, against the page it came from. When the documents don't answer the question, the system says "not found" instead of guessing.

**Why:** compliance teams can't use an AI answer they can't check. Here every citation links to a document and page, and an answer is shown only if all of its quotes appear word for word in the retrieved pages.

## How it works

```
PDF ──Docling──> blocks with page numbers ──> section-aware chunks (~230 tokens) ──> Postgres
                                                                                  (pgvector + full-text)

question ──> vector search (top 20) ─┐
         └─> keyword search (top 20) ┴─> rank fusion (RRF) ─> cross-encoder rerank ─> top 5 chunks
                                                                                         │
         refuse if best rerank score < -6 <──────────────────────────────────────────────┤
                                                                                         ▼
         LLM writes JSON: answer + quotes ──> code checks every quote on the real pages ──> answer
                                              (any failed quote: the whole answer is refused)
```

- **Search:** meaning (bge-small embeddings, HNSW index) plus words (Postgres full-text search with IDF weighting, so a rare term like "36D" outweighs a common one like "NBFC"), fused by reciprocal rank and reordered by an ms-marco MiniLM cross-encoder. Embeddings and reranking run locally.
- **Answers:** `gemini-3.5-flash-lite` at temperature 0, replying in a Pydantic-validated JSON shape. The model never writes a page number: it quotes, and code finds the page.
- **Checks:** quotes must appear word for word, ignoring case and spacing, on a retrieved page, including across a page break. If two sources give different values for the same rule, the answer says so and sets a `sources_disagree` flag.
- **Tenants:** Postgres row-level security. Each connection sees only its own tenant's rows, and with no tenant set, every table looks empty.

## Results

Measured on 30 hand-written questions: 20 used for tuning every decision, and 10 locked and run once at the end. These are small samples (one question moves Recall by about 0.07 to 0.12), so read them as evidence, not proof.

**Retrieval**

| Version | Tuning R@1 | Tuning R@5 | Tuning MRR | Locked R@1 | Locked R@5 | Locked MRR |
|---|---|---|---|---|---|---|
| v0 vector only | 0.733 | 0.867 | 0.786 | 1.0 | 1.0 | 1.0 |
| v1 + keyword search, fused | 0.733 | 0.933 | 0.842 | 1.0 | 1.0 | 1.0 |
| v2 + cross-encoder rerank | 0.933 | 1.0 | 0.967 | 0.875 | 1.0 | 0.938 |

On the tuning set, the reranker fixed exact paragraph lookups that rank fusion had buried. The locked set hit a ceiling (plain vector search was already perfect), so it cannot confirm that gain.

**Answers**

| | Tuning (15 answerable, 5 not) | Locked (8 answerable, 2 not) |
|---|---|---|
| Unanswerable questions refused | 5/5 | 2/2 |
| Answerable questions wrongly refused | 1/15 | 0/8 |
| Quotes passing the code check | 26/27 | 20/20 |
| Answers citing the correct page | 14/14 | 8/8 |

An LLM judge (`gemma-4-26b-a4b-it`, a different model family) agreed with my own labels on faithfulness in 5 of 6 answers. It passed every answer on relevance, so its relevance score is not reported.

**Experiments**

- **Chunking:** section-aware chunks ranked the right page first in 14/15 tuning questions, against 11/15 for naive 500-token chunks, at half the tokens sent to the model. Naive chunks matched on Recall@5 only because each one covers more pages.
- **Prompt injection:** 9 of 10 direct attacks were blocked. The one that worked only appended a word to the attacker's own answer. A planted page with a false rule and hidden instructions never got its instructions followed; its false value was shown, flagged as conflicting with the real rule, in 2 of 3 attempts and ignored in the third.
- **Tenant isolation:** 4 tests, including a secret document invisible to another tenant by both keyword and vector search. The first run caught a real bug: the app connected as a Postgres superuser, which bypasses row-level security.

The full reasoning, numbers and failures for each decision are in [decisions.md](decisions.md).

## Run it

You need [uv](https://docs.astral.sh/uv/), Docker, and an API key for an OpenAI-compatible model (the defaults use Google's Gemini API).

```bash
uv sync
cp .env.example .env              # then put your key after LLM_API_KEY=
docker compose up -d --wait       # Postgres with pgvector on port 5433; tables and tenants are created on first start
uv run python -m regrag.ingest.load   # chunk, embed and load the 3 documents (first run downloads the local models)
uv run pytest                     # 71 tests
```

Ask a question:

```bash
uv run python -m scripts.ask "What provision applies when lease rentals are overdue for 18 months?"
```

Run the evaluations:

```bash
uv run python -m evals.run_retrieval --version v2 --set tune   # no model calls
uv run python -m evals.run_answers --set tune                  # about 20 model calls
uv run python -m evals.run_judge --set tune
uv run python -m evals.run_attacks
```

The parsed documents are included in `corpus/parsed/`, so the PDFs are not needed. To parse them yourself, download each PDF from its link in [corpus/manifest.csv](corpus/manifest.csv) into `corpus/pdfs/`, delete the matching JSON file, and run `uv run python -m regrag.ingest.parse`.

## Project layout

```
regrag/ingest/       parse PDFs, chunk, embed, load
regrag/retrieval/    vector, keyword, fusion, rerank, and the v0/v1/v2 pipeline
regrag/generation/   prompt, answer schema, citation checker, answer_question
regrag/judge.py      LLM judge for faithfulness and relevance
evals/               questions, metrics, and the evaluation scripts; results in evals/results/
migrations/          tenants and row-level security
scripts/ask.py       ask one question from the terminal
```

## Known limitations

- **A citation proves a quote is in the documents, not that it is true.** A planted document with a false rule passes the check, so the real defence is controlling what gets ingested.
- **A quote can be real while the answer misstates it.** The code checks quotes, not the model's own sentences. Faithfulness is only measured offline by the LLM judge.
- **Footnotes are treated as normal text.** One sentence split by a page break and two footnotes was refused (the wrong refusal in the tuning set).
- **The small model doesn't follow every rule.** For example, it sometimes adds a true but unquoted detail.
- **The questions are few,** and the same person wrote both sets with the documents open.
- **Not built yet:** a web interface, a login and API (scripts use a default tenant), deployment, and CI.

## Source and disclaimer

The documents are published by the [Reserve Bank of India](https://www.rbi.org.in). This project is not affiliated with RBI. Answers may be wrong or incomplete, so always check the cited page in the official document. Nothing here is legal advice.