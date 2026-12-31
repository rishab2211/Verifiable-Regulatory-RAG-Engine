"""Score one search version on one question set.

    uv run python -m evals.run_retrieval --version v0 --set tune
"""

import argparse
import json
import statistics
import subprocess
import time
from datetime import datetime
from pathlib import Path

from evals.metrics import recall_at_k, reciprocal_rank
from regrag.db import get_conn
from regrag.retrieval.pipeline import retrieve

K = 10  # fetch 10, so Recall@1, @5 and @10 all come from one search


def load_questions(name: str) -> list[dict]:
    lines = Path(f"evals/questions_{name}.jsonl").read_text().splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def summarise(rows: list[dict]) -> dict:
    return {
        "n": len(rows),
        "recall@1": round(statistics.mean(r["recall@1"] for r in rows), 3),
        "recall@5": round(statistics.mean(r["recall@5"] for r in rows), 3),
        "recall@10": round(statistics.mean(r["recall@10"] for r in rows), 3),
        "mrr": round(statistics.mean(r["rr"] for r in rows), 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v0")
    parser.add_argument("--set", default="tune", choices=["tune", "locked"])
    parser.add_argument("--table", default="chunks")
    args = parser.parse_args()

    # Retrieval is only scored on questions that have a right page.
    questions = [q for q in load_questions(args.set) if q["answerable"]]
    rows, timings = [], []
    with get_conn() as conn:
        retrieve(conn, "warm up", args.version, table=args.table)  # load models before timing
        for q in questions:
            start = time.perf_counter()
            hits = retrieve(conn, q["question"], args.version, top_n=K, table=args.table)
            timings.append((time.perf_counter() - start) * 1000)
            rows.append({
                "id": q["id"], "type": q["type"],
                "recall@1": recall_at_k(hits, q["gold"], 1),
                "recall@5": recall_at_k(hits, q["gold"], 5),
                "recall@10": recall_at_k(hits, q["gold"], 10),
                "rr": reciprocal_rank(hits, q["gold"]),
                "top5": [f"{h.document_id}:{h.page_start}-{h.page_end}" for h in hits[:5]],
            })

    by_type = {t: summarise([r for r in rows if r["type"] == t])
               for t in sorted({r["type"] for r in rows})}
    result = {
        "version": args.version, "set": args.set,
        "date": datetime.now().isoformat(timespec="seconds"),
        "commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                                 capture_output=True, text=True, check=False).stdout.strip(),
        "overall": summarise(rows), "by_type": by_type,
        "median_ms": round(statistics.median(timings), 1),
        "questions": rows,
    }
    suffix = "" if args.table == "chunks" else f"_{args.table}"
    out = Path(f"evals/results/retrieval_{args.version}_{args.set}{suffix}.json")
    out.write_text(json.dumps(result, indent=1))

    print(f"{args.version} on {args.set} ({len(rows)} answerable questions), "
          f"median {result['median_ms']} ms")
    print(f"{'type':<10} {'n':>2} {'R@1':>5} {'R@5':>5} {'R@10':>5} {'MRR':>5}")
    for name, s in [*by_type.items(), ("ALL", result["overall"])]:
        print(f"{name:<10} {s['n']:>2} {s['recall@1']:>5} {s['recall@5']:>5} "
              f"{s['recall@10']:>5} {s['mrr']:>5}")
    for r in rows:
        if r["recall@5"] == 0:
            print(f"  missed {r['id']}: top5 {r['top5']}")


if __name__ == "__main__":
    main()
