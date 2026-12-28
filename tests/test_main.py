"""Tests for extractor.__main__. No API calls and no real PDFs: both are faked."""

from pathlib import Path

import extractor.__main__ as cli
from extractor.schema import ExtractedField, Extraction

PAGES = [
    "This Agreement is made between Alpha Ltd. and Beta Inc.",
    "This Agreement shall be governed by the laws\nof the State of New York.",
]

NOT_FOUND = ExtractedField(found=False, value=None, quote=None)


def _fake_pipeline(monkeypatch, extraction: Extraction) -> None:
    """Replace PDF reading and the model call with fixed results."""
    monkeypatch.setattr(cli, "extract_pages", lambda path: PAGES)
    monkeypatch.setattr(cli, "extract", lambda pages: extraction)


def test_process_file_returns_one_row_per_field(monkeypatch):
    extraction = Extraction(
        parties=ExtractedField(
            found=True, value="Alpha Ltd.; Beta Inc.", quote="between Alpha Ltd. and Beta Inc."
        ),
        governing_law=ExtractedField(
            found=True, value="New York", quote="governed by the laws of the State of New York"
        ),
        notice_to_terminate_renewal=NOT_FOUND,
    )
    _fake_pipeline(monkeypatch, extraction)

    rows = cli.process_file(Path("contract.pdf"))

    assert rows == [
        ("contract.pdf", "parties", "Alpha Ltd.; Beta Inc.", "exact p.1"),
        ("contract.pdf", "governing_law", "New York", "normalised p.2"),
        ("contract.pdf", "notice_to_terminate_renewal", "not found", "-"),
    ]


def test_process_file_flags_quote_that_is_not_in_the_contract(monkeypatch):
    extraction = Extraction(
        parties=NOT_FOUND,
        governing_law=ExtractedField(
            found=True, value="Delaware", quote="governed by the laws of the State of Delaware"
        ),
        notice_to_terminate_renewal=NOT_FOUND,
    )
    _fake_pipeline(monkeypatch, extraction)

    rows = cli.process_file(Path("contract.pdf"))

    assert rows[1] == ("contract.pdf", "governing_law", "Delaware", "NOT VERIFIED")


def test_main_prints_rows_for_every_pdf_in_sorted_order(monkeypatch, tmp_path, capsys):
    (tmp_path / "b.pdf").touch()
    (tmp_path / "a.pdf").touch()
    (tmp_path / "notes.txt").touch()
    monkeypatch.setattr(cli, "process_file", lambda path: [(path.name, "parties", "X", "exact p.1")])
    monkeypatch.setattr("sys.argv", ["extractor", str(tmp_path)])

    cli.main()

    assert capsys.readouterr().out.splitlines() == [
        "a.pdf | parties | X | exact p.1",
        "b.pdf | parties | X | exact p.1",
    ]


def test_main_keeps_going_when_one_contract_fails(monkeypatch, tmp_path, capsys):
    (tmp_path / "a.pdf").touch()
    (tmp_path / "b.pdf").touch()

    def fake_process(path):
        if path.name == "a.pdf":
            raise RuntimeError("Model returned no text")
        return [(path.name, "parties", "X", "exact p.1")]

    monkeypatch.setattr(cli, "process_file", fake_process)
    monkeypatch.setattr("sys.argv", ["extractor", str(tmp_path)])

    cli.main()

    assert capsys.readouterr().out.splitlines() == [
        "a.pdf | - | ERROR: Model returned no text | -",
        "b.pdf | parties | X | exact p.1",
    ]
