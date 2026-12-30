# Decisions

Each entry: what we chose, why, and the number or problem behind it.

## Task 1: Setup
- **One Postgres for vectors, keyword search and page text.** Fewer services to run, and one SQL query can combine them. Cost: a dedicated vector database may scale better at many millions of chunks.
- **A separate `pages` table.** The citation check needs the full page text, not the chunk the model was shown.
- **`tsv` is a generated column.** Postgres keeps it in step with the content, so our code cannot forget to update it.
- **Port 5433.** Another project's Postgres already uses 5432.

## Task 2: Corpus and parsing
- **Corpus:** 3 current NBFC Master Directions, 116 pages. RBI's file server blocks scripted downloads, so the PDFs are saved by hand.
- **Docling, not plain text extraction.** It returns tables with rows and columns kept, and a page number for every block. Cost: it needs PyTorch and took about 3 minutes, so it runs offline once and the result is saved in `corpus/parsed/`.
- **Parsed JSON is committed to git.** The PDFs cannot be downloaded by a script, and the three files total only about 316 KB, so anyone can use the same input without parsing. In production, or with hundreds of documents, these would live in file storage and be rebuilt by a job.
- **Check:** compared with `pdftotext`, parsed pages keep 99.4 to 99.6% of words. This shows that words are present, not that table cells are in the right place.
- **Known problems:**
  - Tables of contents (pages 1-3) are read as tables or text. They match many questions but answer none, so the chunker must drop them.
  - Merged cells are repeated. One form on page 34 of `responsible-business-conduct` becomes 24,000 characters.
  - Tables that cross a page break are split in two, and the second half loses its header row (`responsible-business-conduct` pages 12-13).
  - Some tables have no header, so the first data row is treated as one (`irac` page 13).

## Task 3: Chunking and loading
- **Result:** 198 chunks from 116 pages, median about 200 tokens. Loading all three documents takes about 10 seconds.
- **Chunks never cross a section.** A new heading always starts a new chunk, and every chunk stores its section path, such as `Chapter II > C. Provisioning Requirements`. The path is also embedded with the text.
- **Tables stay whole.** Half a table is worse than none, because the numbers lose their row labels.
- **Long paragraphs are split at sentence ends, not mid-sentence.**
- **Tables of contents are dropped** (any line with five or more dots in a row). They name every topic but answer nothing.
- **Bug found by looking at the data:** the parser marked "30. Project Finance" as a section heading. Paragraphs 31 and 32 (doubtful assets) were then labelled Project Finance. Numbered paragraph titles are now treated as text, which also merged 6 small chunks.
- **Limit:** 7 chunks are over the embedding model's 512-token limit, all large tables or forms, the biggest 2,915 tokens. Only their first 512 tokens are embedded. Keyword search still sees all of the text.
- **Token counts use the embedding model's own tokenizer**, not a word count, because that is the limit that matters.
- **Questions get the instruction the model's authors recommend** ("Represent this sentence for searching relevant passages: "). The library does not add it.

## Task 4-5: Vector search and the first measurement
- **Questions:** 30 hand-written, each checked against the parsed text. 20 for tuning, 10 locked. Types: exact lookup, table value, multi-section, everyday wording and unanswerable (7 in total). Every answer has a gold page and a short expected answer.
- **Cut:** no "withdrawn rule" questions. All three documents are current, so there is nothing withdrawn to test.
- **A hit counts** if it is from the right document and its page range covers a gold page. For multi-section questions, one gold page is enough, so Recall flatters them.
- **v0 (vector only), tuning set, 15 answerable:** Recall@1 0.733, Recall@5 0.867, Recall@10 0.933, MRR 0.786. Median search time 10 ms.
- **Misses:**
  - t05, "What does paragraph 36D require...": the exact paragraph number failed, as predicted. To the model, "36D" carries almost no meaning.
  - t20, "lending app... cancel without penalty": everyday wording did not match "cooling-off period". Right page at rank 6-10.
- **Warning:** 15 questions is a small sample. One question moves Recall by 0.067.
