"""Command-line entry point: python -m extractor data/samples/ [data/results/]"""
import sys
from pathlib import Path

from extractor.llm import extract, MODEL
from extractor.pdf import extract_pages
from extractor.schema import ContractResult, FieldResult
from extractor.verify import verify

_FIELDS = ["parties", "governing_law", "notice_to_terminate_renewal"]

Row = tuple[str, str, str, str]


def analyse_file(path: Path) -> ContractResult:
    """Run the pipeline for one contract and return the full result."""
    pages = extract_pages(path)
    extraction = extract(pages)

    fields = []
    for name in _FIELDS:
        field = getattr(extraction, name)
        if not field.found:
            fields.append(FieldResult(name=name, found=False, value=None, quote=None, page=None, level=None))
            continue

        match = verify(field.quote, pages)
        fields.append(FieldResult(
            name=name,
            found=True,
            value=field.value,
            quote=field.quote,
            page=match.page if match else None,
            level=match.level if match else None,
        ))
    return ContractResult(file=path.name, model=MODEL, fields=fields)


def to_rows(result: ContractResult) -> list[Row]:
    """Format a result as the rows printed on the command line."""
    rows = []
    for field in result.fields:
        if not field.found:
            value, verified = "not found", "-"
        elif field.page is None:
            value, verified = field.value, "NOT VERIFIED"
        else:
            value, verified = field.value, f"{field.level} p.{field.page}"
        rows.append((result.file, field.name, value, verified))
    return rows


def main() -> None:
    """Process every PDF in a folder, print the rows and optionally save JSON.

    Usage: python -m extractor <folder with PDFs> [<folder for JSON results>]
    With a second folder, one <pdf name>.json per contract is written there.
    """
    if len(sys.argv) not in (2, 3):
        print("Usage: python -m extractor <folder with PDFs> [<folder for JSON results>]")
        sys.exit(1)

    output_dir = Path(sys.argv[2]) if len(sys.argv) == 3 else None
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)

    for path in sorted(Path(sys.argv[1]).glob("*.pdf")):
        try:
            result = analyse_file(path)
        except Exception as error:  # one bad contract must not stop the run
            print(" | ".join((path.name, "-", f"ERROR: {error}", "-")))
            continue

        if output_dir:
            json_path = output_dir / f"{path.stem}.json"
            json_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
        for row in to_rows(result):
            print(" | ".join(row))


if __name__ == "__main__":
    main()
