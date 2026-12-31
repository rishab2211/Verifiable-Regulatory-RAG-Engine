"""Run every question through the full system and score the answers.

    uv run python -m evals.run_answers --set tune
"""

import argparse
import json
import time
from datetime import datetime
from pathlib import Path

from evals.run_retrieval import load_questions
from regrag.db import get_conn
from regrag.generation.answer import answer_question

SECONDS_BETWEEN_CALLS = 4.5  # free tier allows 15 requests a minute


def cites_gold_page(answer, gold: list[dict]) -> bool:
    return any(
        c.document_id == g["document_id"] and c.page == g["page"]
        for c in answer.citations
        for g in gold
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default="tune", choices=["tune", "locked"])
    args = parser.parse_args()

    rows = []
    with get_conn() as conn:
        for q in load_questions(args.set):
            start = time.perf_counter()
            a = answer_question(conn, q["question"])
            seconds = time.perf_counter() - start
            rows.append({
                "id": q["id"], "type": q["type"], "answerable": q["answerable"],
                "status": a.status, "answer": a.answer, "seconds": round(seconds, 2),
                "kept": len(a.citations), "dropped": a.dropped,
                "gold_page_cited": cites_gold_page(a, q["gold"]),
                "citations": [c.model_dump() for c in a.citations],
                "dropped_quotes": a.dropped_quotes,
                "sources_disagree": a.sources_disagree,
            })
            print(f"{q['id']}  {a.status:10}  kept {len(a.citations)} dropped {a.dropped}  "
                  f"{seconds:.1f}s  {q['question'][:50]}")
            time.sleep(SECONDS_BETWEEN_CALLS)

    answerable = [r for r in rows if r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"]]
    answered = [r for r in answerable if r["status"] == "answered"]
    kept = sum(r["kept"] for r in rows)
    dropped = sum(r["dropped"] for r in rows)

    summary = {
        "correct_refusals": f"{sum(r['status'] == 'not_found' for r in unanswerable)}/{len(unanswerable)}",
        "wrong_refusals": f"{sum(r['status'] == 'not_found' for r in answerable)}/{len(answerable)}",
        "citation_pass_rate": f"{kept}/{kept + dropped}",
        "gold_page_cited": f"{sum(r['gold_page_cited'] for r in answered)}/{len(answered)}",
    }
    print("\n", json.dumps(summary, indent=1))

    result = {"set": args.set, "date": datetime.now().isoformat(timespec="seconds"),
              "summary": summary, "questions": rows}
    Path(f"evals/results/answers_{args.set}.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()