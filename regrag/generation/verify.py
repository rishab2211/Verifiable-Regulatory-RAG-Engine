"""Check, in plain code, that a quote really appears on a page."""

import re

MIN_QUOTE_CHARS = 10  # shorter quotes prove nothing ("30" appears everywhere)


def normalise(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[|\-]+", " ", text)  # table bars and dashes become spaces
    text = re.sub(r"\s+", " ", text)  # many spaces / line breaks become one space
    return text.strip()


def find_page(quote: str, pages: dict[int, str]) -> int | None:
    """Return the page where the quote starts, or None if it is on none of these pages."""
    wanted = normalise(quote)
    if len(wanted) < MIN_QUOTE_CHARS:
        return None
    cleaned = {page: normalise(text) for page, text in pages.items()}
    for page in sorted(cleaned):
        if wanted in cleaned[page]:
            return page
    # A quote can run over a page break: try each page joined with the NEXT page only.
    for page in sorted(cleaned):
        if page + 1 in cleaned and wanted in f"{cleaned[page]} {cleaned[page + 1]}":
            return page
    return None