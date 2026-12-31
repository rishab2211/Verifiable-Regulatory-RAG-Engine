"""The web API: the page, questions, and the PDFs that citations link to."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import APIError
from pydantic import BaseModel, ConfigDict, Field

from regrag.db import get_conn
from regrag.generation.answer import answer_question
from regrag.generation.schema import Answer

app = FastAPI(title="Verifiable Regulatory RAG")
WEB_DIST = Path(__file__).parent.parent / "web" / "dist"  # the built React app
PDFS = Path("corpus/pdfs")


class Query(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)  # "   " becomes "" and fails min_length
    question: str = Field(min_length=3, max_length=500)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/query", response_model=Answer)
def query(q: Query) -> Answer:
    try:
        with get_conn() as conn:
            return answer_question(conn, q.question)
    except APIError:
        raise HTTPException(503, "The language model is not responding. Try again in a minute.")


@app.get("/pdf/{document_id}")
def pdf(document_id: str) -> FileResponse:
    with get_conn() as conn:
        row = conn.execute("SELECT file_name FROM documents WHERE id = %s", (document_id,)).fetchone()
    if row is None or not (PDFS / row[0]).is_file():
        raise HTTPException(404, "There is no PDF for this document.")
    return FileResponse(PDFS / row[0], media_type="application/pdf")


# After `npm run build`, FastAPI also serves the React app, so a demo needs one server.
# Mounted last, so /query, /pdf and /health above are matched first.
if WEB_DIST.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")