"""Check, in plain code, that a quote really appears on a page."""

import re

MIN_QUOTE_CHARS = 10  # shorter quotes prove nothing ("30" appears everywhere)


def normalise(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[|\-]+", " ", text)  # table bars and dashes become spaces
    text = re.sub(r"\s+", " ", text)  # many spaces / line breaks become one space
    return text.strip()


def find_page(quote: str, pages: dict[int, str]) -> int | None:
    """Return the page number that contains the quote, or None if no page does."""
    wanted = normalise(quote)
    if len(wanted) < MIN_QUOTE_CHARS:
        return None
    for page, text in sorted(pages.items()):
        if wanted in normalise(text):
            return page
    return None