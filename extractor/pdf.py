from pathlib import Path
import pypdf
import re
import unicodedata

"""PDF to text with page numbers, plus text normalisation. (Block 1)"""
_RE_COMBINE_WHITESPACE = re.compile(r"\s+")
_TYPOGRAPHIC_TO_ASCII = str.maketrans({
    "\u201c": '"',
    "\u201d": '"',
    "\u2018": "'",
    "\u2019": "'",
    "\u2013": "-",
    "\u2014": "-"
})

def extract_pages(path: Path) -> list[str]:
    """Return the text of each page. index 0 is page 1."""
    reader = pypdf.PdfReader(str(path))
    pages = reader.pages
    pages_text = []
    for page in pages:
        pages_text.append(page.extract_text())
    return pages_text


def normalise(text: str) -> str:
    """Return text in a canonical form for comparing quotes."""
    """Replace ligatures"""
    text = unicodedata.normalize("NFKC", text)
    text = text.lower()
    text = text.strip()
    text = text.replace("\n", " ").replace("\r", " ")
    text = _RE_COMBINE_WHITESPACE.sub(" ", text)
    """Replace ascii character from list with whitespace."""
    text = text.translate(_TYPOGRAPHIC_TO_ASCII)


    return text
