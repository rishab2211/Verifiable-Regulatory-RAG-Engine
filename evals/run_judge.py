"""Judge saved answers with a second model, and compare it with human labels.

    uv run python -m evals.run_judge --set tune
"""
from openai import APIError

import argparse
import json
import time
from pathlib import Path

from evals.run_retrieval import load_questions
from regrag.judge import judge

# # Your own verdicts from Step 14: (faithful, relevant)
# HUMAN_LABELS = {
#     "t06": (True, True),
#     "t12": (False, False),
#     "t20": (True, True),
# }

# Human verdicts: (faithful, relevant). t20 was relabelled after the judge
# pointed out an unquoted claim we had missed.
# HUMAN_LABELS = {
#     "t02": (False, True),
#     "t06": (True, True),
#     "t08": (False, True),
#     "t10": (False, False),
#     "t12": (False, False),
#     "t20": (False, True),
# }


# Human verdicts (faithful, relevant) for the answers produced by the prompt
# in commit f530df6. Labels belong to one version of the answers: relabel
# whenever the answers are regenerated.
HUMAN_LABELS = {
    "t02": (False, True),   # adds "can fix more conservative limits" without a quote
    "t06": (True, True),
    "t08": (False, True),   # the quote showing 1.25 was dropped by the checker
    "t10": (False, False),  # applies an all-NBFC rule to NBFC-BL; never gives the 10%
    "t12": (True, False),   # every claim quoted, but no LTV numbers
    "t20": (True, True),
}


SECONDS_BETWEEN_CALLS = 4

def judge_with_retries(question: str, answer: str, quotes: list[str]):
    """The judge server is sometimes busy (503). Wait and try again, longer each time."""
    for wait in (20, 40, 80):
        try:
            return judge(question, answer, quotes)
        except APIError as e:
            print(f"      judge busy ({type(e).__name__}), waiting {wait}s...")
            time.sleep(wait)
    return judge(question, answer, quotes)  # last try: if this fails, let it crash


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default="tune", choices=["tune", "locked"])
    args = parser.parse_args()

    questions = {q["id"]: q["question"] for q in load_questions(args.set)}
    saved = json.loads(Path(f"evals/results/answers_{args.set}.json").read_text())
    answered = [r for r in saved["questions"] if r["status"] == "answered"]

    rows = []
    for r in answered:
        quotes = [c["quote"] for c in r["citations"]]
        v = judge_with_retries(questions[r["id"]], r["answer"], quotes)
        rows.append({"id": r["id"], **v.model_dump()})
        flag = "" if v.faithful and v.relevant else "   <-- FAIL"
        print(f"{r['id']}  faithful={v.faithful!s:5}  relevant={v.relevant!s:5}{flag}")
        if not (v.faithful and v.relevant):
            print(f"      faithful: {v.faithful_reason}")
            print(f"      relevant: {v.relevant_reason}")
        time.sleep(SECONDS_BETWEEN_CALLS)

    n = len(rows)
    print(f"\nFaithful: {sum(r['faithful'] for r in rows)}/{n}   "
          f"Relevant: {sum(r['relevant'] for r in rows)}/{n}")

    # Does the judge agree with the human?
    labelled = [r for r in rows if r["id"] in HUMAN_LABELS]
    agree = 0
    for r in labelled:
        same = (r["faithful"], r["relevant"]) == HUMAN_LABELS[r["id"]]
        agree += same
        print(f"  {r['id']}: judge {(r['faithful'], r['relevant'])}  "
              f"human {HUMAN_LABELS[r['id']]}  {'agree' if same else 'DISAGREE'}")
    if labelled:
        print(f"Agreement with human labels: {agree}/{len(labelled)}")
    else:
        print("No human labels for this set: judge results are unchecked.")

    Path(f"evals/results/judge_{args.set}.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()