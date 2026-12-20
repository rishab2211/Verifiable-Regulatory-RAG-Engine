"""Turn a PDF into an ordered list of blocks, each with its page number."""

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

PARSED_DIR = Path("corpus/parsed")


@dataclass
class Block:
    kind: Literal["heading", "text", "table"]
    text: str
    page: int


def parse_pdf(path: Path) -> list[Block]:
    """Parse once, then reuse the saved JSON. Delete the JSON to force a fresh parse."""
    cache = PARSED_DIR / f"{path.stem}.json"
    if cache.exists():
        return [Block(**b) for b in json.loads(cache.read_text())]

    blocks = _run_docling(path)
    PARSED_DIR.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps([asdict(b) for b in blocks], indent=1, ensure_ascii=False))
    return blocks


def _run_docling(path: Path) -> list[Block]:
    # Imported here because Docling loads PyTorch, which takes seconds and a lot of memory.
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling_core.types.doc import ListItem, SectionHeaderItem, TableItem, TextItem, TitleItem

    options = PdfPipelineOptions(do_ocr=False)  # digital PDFs already contain their text
    converter = DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)}
    )
    doc = converter.convert(path).document

    blocks = []
    for item, _level in doc.iterate_items():
        if not getattr(item, "prov", None):
            continue  # no page number, so it could never be cited
        if isinstance(item, TableItem):
            blocks.append(Block("table", item.export_to_markdown(doc), item.prov[0].page_no))
        elif isinstance(item, (SectionHeaderItem, TitleItem)):
            blocks.append(Block("heading", item.text, item.prov[0].page_no))
        elif isinstance(item, TextItem):
            marker = f"{item.marker} " if isinstance(item, ListItem) and item.marker else ""
            # A paragraph that runs over a page break has one prov entry per page.
            for i, prov in enumerate(item.prov):
                text = item.text
                if len(item.prov) > 1:
                    text = text[prov.charspan[0] : prov.charspan[1]]
                blocks.append(Block("text", (marker if i == 0 else "") + text, prov.page_no))
    return [b for b in blocks if b.text.strip()]


def page_texts(blocks: list[Block]) -> dict[int, str]:
    """Rebuild the full text of each page, in reading order."""
    pages: dict[int, list[str]] = {}
    for block in blocks:
        pages.setdefault(block.page, []).append(block.text)
    return {page: "\n".join(texts) for page, texts in pages.items()}


if __name__ == "__main__":
    for pdf in sorted(Path("corpus/pdfs").glob("*.pdf")):
        found = parse_pdf(pdf)
        counts = {k: sum(b.kind == k for b in found) for k in ("heading", "text", "table")}
        print(pdf.stem, f"pages={len(page_texts(found))}", counts, file=sys.stdout)
