"""A second model judges each answer: is it faithful to its quotes, and does it answer the question?"""

import json


def extract_json(text: str) -> dict:
    """Return the JSON object in a model's reply, ignoring thoughts, code fences and extra words."""
    if "</thought>" in text:
        text = text.rsplit("</thought>", 1)[1]  # keep only what comes after the thoughts
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        raise ValueError(f"no JSON object in reply: {text[:100]!r}")
    return json.loads(text[start : end + 1])