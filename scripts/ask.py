"""Ask one question from the terminal:  uv run python -m scripts/ask.py "your question" """

import sys

from regrag.db import get_conn
from regrag.generation.answer import answer_question

question = sys.argv[1]
with get_conn() as conn:
    a = answer_question(conn, question)

print(f"\nQ: {question}")
print(f"STATUS: {a.status}   (citations dropped by the checker: {a.dropped})")
print(f"ANSWER: {a.answer}")
if a.sources_disagree:
    print("WARNING: the sources disagree. Check each citation and its document.")
for c in a.citations:
    print(f"  [{c.title}, {c.document_id}, page {c.page}] \"{c.quote}\"")