"""Tests for extractor.__main__. No API calls and no real PDFs: both are faked."""

from pathlib import Path

import extractor.__main__ as cli
from extractor.schema import ContractResult, ExtractedField, Extraction, FieldResult

PAGES = [
    "This Agreement is made between Alpha Ltd. and Beta Inc.",
    "This Agreement shall be governed by the laws\nof the State of New York.",
]

NOT_FOUND = ExtractedField(found=False, value=None, quote=None)

EXTRACTION = Extraction(
    parties=ExtractedField(
        found=True, value="Alpha Ltd.; Beta Inc.", quote="between Alpha Ltd. and Beta Inc."
    ),
    governing_law=ExtractedField(
        found=True, value="New York", quote="governed by the laws of the State of New York"
    ),
    notice_to_terminate_renewal=NOT_FOUND,
)

RESULT = ContractResult(
    file="contract.pdf",
    model="test-model",
    fields=[
        FieldResult(
            name="parties", found=True, value="Alpha Ltd.; Beta Inc.",
            quote="between Alpha Ltd. and Beta Inc.", page=1, level="exact",
        ),
        FieldResult(
            name="governing_law", found=True, value="Delaware",
            quote="governed by the laws of the State of Delaware", page=None, level=None,
        ),
        FieldResult(
            name="notice_to_terminate_renewal", found=False, value=None,
            quote=None, page=None, level=None,
        ),
    ],
)


def _fake_pipeline(monkeypatch, extraction: Extraction) -> None:
    """Replace PDF reading and the model call with fixed results."""
    monkeypatch.setattr(cli, "extract_pages", lambda path: PAGES)
    monkeypatch.setattr(cli, "extract", lambda pages: extraction)


# --- analyse_file ---


def test_analyse_file_returns_one_field_result_per_field(monkeypatch):
    _fake_pipeline(monkeypatch, EXTRACTION)

    result = cli.analyse_file(Path("contract.pdf"))

    assert result.file == "contract.pdf"
    assert result.model == cli.MODEL
    assert [field.name for field in result.fields] == [
        "parties", "governing_law", "notice_to_terminate_renewal",
    ]


def test_analyse_file_keeps_quote_page_and_level_of_a_verified_field(monkeypatch):
    _fake_pipeline(monkeypatch, EXTRACTION)

    parties, governing_law, _ = cli.analyse_file(Path("contract.pdf")).fields

    assert parties == FieldResult(
        name="parties", found=True, value="Alpha Ltd.; Beta Inc.",
        quote="between Alpha Ltd. and Beta Inc.", page=1, level="exact",
    )
    assert (governing_law.page, governing_law.level) == (2, "normalised")


def test_analyse_file_reports_a_field_that_is_not_found(monkeypatch):
    _fake_pipeline(monkeypatch, EXTRACTION)

    notice = cli.analyse_file(Path("contract.pdf")).fields[2]

    assert notice == FieldResult(
        name="notice_to_terminate_renewal", found=False, value=None,
        quote=None, page=None, level=None,
    )


def test_analyse_file_keeps_an_unverified_quote_without_page_and_level(monkeypatch):
    extraction = EXTRACTION.model_copy(
        update={
            "governing_law": ExtractedField(
                found=True, value="Delaware", quote="governed by the laws of the State of Delaware"
            )
        }
    )
    _fake_pipeline(monkeypatch, extraction)

    governing_law = cli.analyse_file(Path("contract.pdf")).fields[1]

    assert governing_law.found is True
    assert governing_law.quote == "governed by the laws of the State of Delaware"
    assert (governing_law.page, governing_law.level) == (None, None)


# --- to_rows ---


def test_to_rows_formats_verified_unverified_and_not_found_fields():
    assert cli.to_rows(RESULT) == [
        ("contract.pdf", "parties", "Alpha Ltd.; Beta Inc.", "exact p.1"),
        ("contract.pdf", "governing_law", "Delaware", "NOT VERIFIED"),
        ("contract.pdf", "notice_to_terminate_renewal", "not found", "-"),
    ]


# --- main ---


def test_main_prints_rows_for_every_pdf_in_sorted_order(monkeypatch, tmp_path, capsys):
    (tmp_path / "b.pdf").touch()
    (tmp_path / "a.pdf").touch()
    (tmp_path / "notes.txt").touch()
    monkeypatch.setattr(cli, "analyse_file", lambda path: RESULT.model_copy(update={"file": path.name}))
    monkeypatch.setattr("sys.argv", ["extractor", str(tmp_path)])

    cli.main()

    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 6
    assert lines[0] == "a.pdf | parties | Alpha Ltd.; Beta Inc. | exact p.1"
    assert lines[3] == "b.pdf | parties | Alpha Ltd.; Beta Inc. | exact p.1"


def test_main_keeps_going_when_one_contract_fails(monkeypatch, tmp_path, capsys):
    (tmp_path / "a.pdf").touch()
    (tmp_path / "b.pdf").touch()

    def fake_analyse(path):
        if path.name == "a.pdf":
            raise RuntimeError("Model returned no text")
        return RESULT.model_copy(update={"file": path.name})

    monkeypatch.setattr(cli, "analyse_file", fake_analyse)
    monkeypatch.setattr("sys.argv", ["extractor", str(tmp_path)])

    cli.main()

    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "a.pdf | - | ERROR: Model returned no text | -"
    assert lines[1] == "b.pdf | parties | Alpha Ltd.; Beta Inc. | exact p.1"


def test_main_writes_one_json_file_per_contract_when_given_an_output_folder(monkeypatch, tmp_path, capsys):
    pdf_dir = tmp_path / "pdfs"
    pdf_dir.mkdir()
    (pdf_dir / "a.pdf").touch()
    (pdf_dir / "b.pdf").touch()
    out_dir = tmp_path / "results" / "nested"  # does not exist yet
    monkeypatch.setattr(cli, "analyse_file", lambda path: RESULT.model_copy(update={"file": path.name}))
    monkeypatch.setattr("sys.argv", ["extractor", str(pdf_dir), str(out_dir)])

    cli.main()

    assert sorted(p.name for p in out_dir.iterdir()) == ["a.json", "b.json"]
    saved = ContractResult.model_validate_json((out_dir / "a.json").read_text(encoding="utf-8"))
    assert saved == RESULT.model_copy(update={"file": "a.pdf"})
    assert len(capsys.readouterr().out.splitlines()) == 6  # rows are still printed


def test_main_writes_no_json_for_a_contract_that_fails(monkeypatch, tmp_path, capsys):
    pdf_dir = tmp_path / "pdfs"
    pdf_dir.mkdir()
    (pdf_dir / "a.pdf").touch()
    out_dir = tmp_path / "results"

    def fake_analyse(path):
        raise RuntimeError("Model returned no text")

    monkeypatch.setattr(cli, "analyse_file", fake_analyse)
    monkeypatch.setattr("sys.argv", ["extractor", str(pdf_dir), str(out_dir)])

    cli.main()

    assert list(out_dir.iterdir()) == []
    assert "ERROR: Model returned no text" in capsys.readouterr().out
