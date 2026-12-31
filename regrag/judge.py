"""A second model judges each answer: is it faithful to its quotes, and does it answer the question?"""

from collections.abc import Callable

from pydantic import BaseModel

from regrag.config import settings
from regrag.llm import ask_json

import json


def extract_json(text: str) -> dict:
    """Return the JSON object in a model's reply, ignoring thoughts, code fences and extra words."""
    if "</thought>" in text:
        text = text.rsplit("</thought>", 1)[1]  # keep only what comes after the thoughts
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        raise ValueError(f"no JSON object in reply: {text[:100]!r}")
    return json.loads(text[start : end + 1])

JUDGE_INSTRUCTIONS = """You check answers that another AI wrote about RBI regulations.
You get a question, an answer, and the quotes that the answer cites.
Judge two things, each true (pass) or false (fail):

1. faithful: every claim in the answer is supported by the quotes. Fail if the answer
   adds a fact not in the quotes, or changes a number, a condition, or how strict a rule is.
2. relevant: the answer actually answers the question. Fail if it avoids the question
   or leaves out the main fact that was asked for.

Reply with JSON only:
{"faithful": true or false, "faithful_reason": "one sentence",
 "relevant": true or false, "relevant_reason": "one sentence"}"""


class Verdict(BaseModel):
    faithful: bool
    faithful_reason: str
    relevant: bool
    relevant_reason: str


def judge(question: str, answer: str, quotes: list[str], ask_model: Callable = ask_json) -> Verdict:
    quote_lines = "\n".join(f"- {q}" for q in quotes)
    prompt = (f"{JUDGE_INSTRUCTIONS}\n\nQuestion: {question}\n\n"
              f"Answer: {answer}\n\nQuotes:\n{quote_lines}")
    # One user message, no system message: some Gemma models reject system messages.
    # The judge thinks before answering; long answers can take ~40 s, so allow 120 s.
    reply = ask_model([{"role": "user", "content": prompt}], model=settings.judge_model, timeout=120)
    return Verdict.model_validate(extract_json(reply))