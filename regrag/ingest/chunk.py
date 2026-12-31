"""Group parsed blocks into chunks of about 350 tokens that never cross a section."""

import re
from collections.abc import Callable
from dataclasses import dataclass

from regrag.ingest.parse import Block

# Five or more dots in a row: the dotted leaders of a table of contents.
TOC_LEADER = re.compile(r"\.{5,}")
TOP_LEVEL = re.compile(r"^(chapter|annex)", re.IGNORECASE)
# "30. Project Finance" is the title of one numbered paragraph, not a section.
PARAGRAPH_TITLE = re.compile(r"^\d+[A-Z]?\.\s")


@dataclass
class Chunk:
    content: str
    page_start: int
    page_end: int
    section_path: str
    token_count: int


def chunk_blocks(
    blocks: list[Block], count_tokens: Callable[[str], int], max_tokens: int = 350
) -> list[Chunk]:
    chunks: list[Chunk] = []
    chapter, section = "", ""
    pending: list[tuple[str, int]] = []  # (text, page) waiting to become one chunk

    def path() -> str:
        return " > ".join(p for p in (chapter, section) if p)

    def flush() -> None:
        if pending:
            text = "\n".join(t for t, _ in pending)
            pages = [p for _, p in pending]
            chunks.append(Chunk(text, min(pages), max(pages), path(), count_tokens(text)))
            pending.clear()

    for block in blocks:
        if TOC_LEADER.search(block.text):
            continue

        if block.kind == "heading" and PARAGRAPH_TITLE.match(block.text):
            block = Block("text", block.text, block.page)

        if block.kind == "heading":
            flush()
            if TOP_LEVEL.match(block.text):
                chapter, section = block.text, ""
            else:
                section = block.text

        elif block.kind == "table":
            # A table is one chunk, whatever its size: half a table is worse than none.
            flush()
            pending.append((block.text, block.page))
            flush()

        else:
            for piece in _split_long(block.text, count_tokens, max_tokens):
                current = "\n".join([t for t, _ in pending] + [piece])
                if pending and count_tokens(current) > max_tokens:
                    flush()
                pending.append((piece, block.page))

    flush()
    return chunks


def _split_long(text: str, count_tokens: Callable[[str], int], max_tokens: int) -> list[str]:
    """Split one paragraph that is too long on its own, at sentence ends."""
    if count_tokens(text) <= max_tokens:
        return [text]
    pieces, current = [], ""
    for sentence in re.split(r"(?<=[.;:])\s+", text):
        candidate = f"{current} {sentence}".strip()
        if current and count_tokens(candidate) > max_tokens:
            pieces.append(current)
            candidate = sentence
        current = candidate
    pieces.append(current)
    return pieces


def chunk_fixed(
    blocks: list[Block], count_tokens: Callable[[str], int], size: int = 512
) -> list[Chunk]:
    """The naive baseline: cut the text every `size` tokens, ignoring headings and tables."""
    chunks: list[Chunk] = []
    words: list[str] = []
    pages: list[int] = []
    tokens = 0

    def flush() -> None:
        nonlocal tokens
        if words:
            text = " ".join(words)
            chunks.append(Chunk(text, min(pages), max(pages), "", count_tokens(text)))
            words.clear()
            pages.clear()
            tokens = 0

    for block in blocks:
        if TOC_LEADER.search(block.text):
            continue  # same rule as chunk_blocks, so only the chunking differs
        for word in block.text.split():
            n = count_tokens(word)
            if words and tokens + n > size:
                flush()
            words.append(word)
            pages.append(block.page)
            tokens += n

    flush()
    return chunks