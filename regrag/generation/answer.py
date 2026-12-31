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

def get_title(conn, document_id: str) -> str:
    row = conn.execute("SELECT title FROM documents WHERE id = %s", (document_id,)).fetchone()
    return row[0]

def locate_quote(conn, quote: str, hits: list, source: int):
    """Find the retrieved chunk whose pages contain the quote: the model's named source first,
    then the others, because models sometimes label a real quote with the wrong source number.
    Returns (hit, page), or None if no retrieved page contains it."""
    order = list(hits)
    if 1 <= source <= len(hits):
        order.insert(0, order.pop(source - 1))  # move the named source to the front
    for hit in order:
        page = find_page(quote, get_pages(conn, hit.document_id, hit.page_start, hit.page_end))
        if page is not None:
            return hit, page
    return None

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
    citations: list[Citation] = []
    dropped_quotes: list[str] = []
    for c in model_answer.citations:
        found = locate_quote(conn, c.quote, hits, c.source)
        if found is None:
            dropped_quotes.append(c.quote)
            continue
        hit, page = found
        citations.append(Citation(document_id=hit.document_id, title=get_title(conn, hit.document_id),
                                  page=page, quote=c.quote))

    # 3. Every claim needs proof: if any quote failed, or none survived, show nothing.
    if dropped_quotes or not citations:
        return Answer(status="not_found", answer=NOT_FOUND_TEXT, citations=[],
                      dropped=len(dropped_quotes), dropped_quotes=dropped_quotes)
    return Answer(status="answered", answer=model_answer.answer, citations=citations, sources_disagree=model_answer.sources_disagree)