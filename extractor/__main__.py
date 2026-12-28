"""Command-line entry point: python -m extractor data/samples/"""
import sys
from pathlib import Path

from extractor.llm import extract
from extractor.pdf import extract_pages
from extractor.verify import verify

_FIELDS = ["parties", "governing_law", "notice_to_terminate_renewal"]

Row = tuple[str, str, str, str]


def process_file(path: Path) -> list[Row]:
    """Return one row per field for a contract: file, field, value, verified.

    The verified column is "-" for a field the contract does not state,
    "<level> p.<page>" for a quote found in the PDF text, and "NOT VERIFIED"
    for a quote that could not be found.
    """
    pages = extract_pages(path)
    extraction = extract(pages)

    rows = []
    for name in _FIELDS:
        field = getattr(extraction, name)
        if not field.found:
            rows.append((path.name, name, "not found", "-"))
            continue

        match = verify(field.quote, pages)
        verified = f"{match.level} p.{match.page}" if match else "NOT VERIFIED"
        rows.append((path.name, name, field.value, verified))
    return rows


def main() -> None:
    """Process every PDF in the given folder and print the rows."""
    if len(sys.argv) != 2:
        print("Usage: python -m extractor <folder with PDFs>")
        sys.exit(1)

    for path in sorted(Path(sys.argv[1]).glob("*.pdf")):
        try:
            rows = process_file(path)
        except Exception as error:  # one bad contract must not stop the run
            rows = [(path.name, "-", f"ERROR: {error}", "-")]
        for row in rows:
            print(" | ".join(row))


if __name__ == "__main__":
    main()
