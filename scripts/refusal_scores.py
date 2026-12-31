"""Print the top reranker score for each tuning question, lowest first."""

import json

from regrag.db import get_conn
from regrag.retrieval.pipeline import retrieve

with open("evals/questions_tune.jsonl") as f:
    questions = [json.loads(line) for line in f]

rows = []
with get_conn() as conn:
    for q in questions:
        best = retrieve(conn, q["question"], version="v2", top_n=1)[0]
        rows.append((best.score, q["answerable"], q["question"]))

for score, answerable, question in sorted(rows):
    label = "answerable" if answerable else "NOT in docs"
    print(f"{score:7.2f}  {label:12}  {question[:70]}")