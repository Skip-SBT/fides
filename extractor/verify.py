"""Quote verification against the page texts. (Block 4)"""
from dataclasses import dataclass
from typing import Literal

from extractor.pdf import normalise


@dataclass(frozen=True)
class Verification:
    """Where a quote was found and how strong the match is."""
    page: int
    level: Literal["exact", "normalised"]


def verify(quote: str, pages: list[str]) -> Verification | None:
    """Return where the quote occurs in the pages, or None if it does not.

    The page is 1-based and is the page on which the quote starts. An exact match
    anywhere wins over a normalised one; a quote that continues on the next page
    is only looked for when no single page contains it.
    """
    if not quote.strip():
        return None

    # Pass 1: exact match on a single page
    for number, page in enumerate(pages, start=1):
        if quote in page:
            return Verification(page=number, level="exact")

    # Pass 2: match on a single page after normalising both sides
    normalised_quote = normalise(quote)
    normalised_pages = [normalise(page) for page in pages]
    for number, page in enumerate(normalised_pages, start=1):
        if normalised_quote in page:
            return Verification(page=number, level="normalised")

    # Pass 3: quote continues on the next page
    for index in range(len(normalised_pages) - 1):
        joined = f"{normalised_pages[index]} {normalised_pages[index + 1]}"
        if normalised_quote in joined:
            return Verification(page=index + 1, level="normalised")

    return None
