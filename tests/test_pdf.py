"""Tests for extractor.pdf. No API calls."""

from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from extractor.pdf import extract_pages, normalise


def test_collapses_runs_of_spaces():
    assert normalise("thirty   days") == "thirty days"


def test_treats_line_breaks_as_single_space():
    assert normalise("thirty\ndays\r\nnotice") == "thirty days notice"


def test_strips_leading_and_trailing_whitespace():
    assert normalise("  thirty days \n") == "thirty days"


def test_lowercases():
    assert normalise("Governing Law") == "governing law"


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("\u201cAgreement\u201d", '"agreement"'),  # curly double quotes
        ("party\u2019s", "party's"),  # curly apostrophe
        ("2019\u20132020", "2019-2020"),  # en dash
        ("notice \u2014 if any", "notice - if any"),  # em dash
    ],
)
def test_maps_typographic_characters_to_ascii(raw, expected):
    assert normalise(raw) == expected


def test_expands_ligatures():
    assert normalise("\ufb01nancial") == "financial"  # "fi" ligature


def test_non_breaking_space_becomes_space():
    assert normalise("thirty\u00a0days") == "thirty days"


def test_same_quote_matches_across_pdf_and_model_style():
    """The point of normalise: PDF text and a model's cleaned quote compare equal."""
    from_pdf = "either party may terminate upon thirty (30)\ndays\u2019  written notice"
    from_model = "either party may terminate upon thirty (30) days' written notice"
    assert normalise(from_pdf) == normalise(from_model)


def test_is_idempotent():
    once = normalise("  The \u201cSupplier\u201d\nshall   notify ")
    assert normalise(once) == once


def test_empty_string_stays_empty():
    assert normalise("") == ""


def test_lowercases_text_produced_by_unicode_normalisation():
    # NFKC turns the trademark sign into "TM"; that must be lowercased too.
    assert normalise("Acme\u2122 Ltd") == "acmetm ltd"


def test_is_idempotent_for_compatibility_characters():
    once = normalise("Acme\u2122 Ltd")
    assert normalise(once) == once


def _write_pdf(path: Path, page_texts: list[str]) -> None:
    """Write a minimal PDF with one line of text per page (empty string = blank page)."""
    writer = PdfWriter()
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    for text in page_texts:
        page = writer.add_blank_page(width=612, height=792)
        if not text:
            continue
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("ascii"))
        page[NameObject("/Contents")] = writer._add_object(stream)
    with path.open("wb") as handle:
        writer.write(handle)


def test_extract_pages_returns_text_per_page_in_order(tmp_path):
    pdf_path = tmp_path / "contract.pdf"
    _write_pdf(pdf_path, ["Governing law: Zurich", "Notice period: thirty days"])

    pages = extract_pages(pdf_path)

    assert len(pages) == 2
    assert "Governing law: Zurich" in pages[0]
    assert "Notice period: thirty days" in pages[1]


def test_extract_pages_keeps_blank_page_as_empty_string(tmp_path):
    # A blank page must stay in the list, otherwise later page numbers shift.
    pdf_path = tmp_path / "contract.pdf"
    _write_pdf(pdf_path, ["First", "", "Third"])

    pages = extract_pages(pdf_path)

    assert len(pages) == 3
    assert pages[1].strip() == ""
    assert "Third" in pages[2]
