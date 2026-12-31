"""Question -> search -> model -> checked answer."""

from collections.abc import Callable

from pydantic import ValidationError

from regrag.config import settings

from regrag.generation.prompts import build_messages
from regrag.generation.schema import Answer, Citation, ModelAnswer
from regrag.generation.verify import find_page
from regrag.llm import ask_json
from regrag.retrieval.pipeline import retrieve

NOT_FOUND_TEXT = "Not found in these documents."


def get_pages(conn, document_id: str, first: int, last: int) -> dict[int, str]:
    """The full text of pages first..last of one document: {page number: text}."""
    rows = conn.execute(
        "SELECT page, content FROM pages WHERE document_id = %s AND page BETWEEN %s AND %s",
        (document_id, first, last),
    ).fetchall()
    return dict(rows)

def should_refuse(hits: list, threshold: float) -> bool:
    """Refuse when nothing was found, or even the best chunk scores below the cut-off."""
    return not hits or hits[0].score < threshold


def answer_question(conn, question: str, ask_model: Callable = ask_json) -> Answer:
    hits = retrieve(conn, question, version="v2", top_n=5)
    if should_refuse(hits, settings.refusal_threshold):
        return Answer(status="not_found", answer=NOT_FOUND_TEXT, citations=[])

    # 1. Ask the model; if its reply does not fit our shape, ask once more.
    messages = build_messages(question, hits)
    model_answer = None
    for _attempt in range(2):
        try:
            model_answer = ModelAnswer.model_validate_json(ask_model(messages))
            break
        except ValidationError:
            continue
    if model_answer is None or model_answer.status == "not_found":
        return Answer(status="not_found", answer=NOT_FOUND_TEXT, citations=[])

    # 2. Check every citation in plain code. Keep only the ones we can prove.
    citations, dropped = [], 0
    for c in model_answer.citations:
        if c.source > len(hits):
            dropped += 1
            continue
        hit = hits[c.source - 1]  # source 1 is hits[0]
        pages = get_pages(conn, hit.document_id, hit.page_start, hit.page_end)
        page = find_page(c.quote, pages)
        if page is None:
            dropped += 1
            continue
        citations.append(Citation(document_id=hit.document_id, page=page, quote=c.quote))

    # 3. No proof, no answer.
    if not citations:
        return Answer(status="not_found", answer=NOT_FOUND_TEXT, citations=[], dropped=dropped)
    return Answer(status="answered", answer=model_answer.answer,
                  citations=citations, dropped=dropped)