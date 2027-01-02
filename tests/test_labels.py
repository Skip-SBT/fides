"""Tests for the gold-label loader. They use a small CSV written to tmp_path,
because the real master_clauses.csv is under data/ and not in the repository."""
import csv

import pytest

from extractor.labels import GoldLabels, _clean_answer, _filename_key, _parse_parties, load_labels

_HEADER = ["Filename", "Parties-Answer", "Governing Law-Answer",
           "Notice Period To Terminate Renewal- Answer"]

_ROWS = [
    # A normal row with all three answers
    ["Healthcare_Reseller Agreement.pdf",
     'Vayyar Imaging Ltd. ("Supplier"); IndeLiving Holdings, Inc. ("Reseller")',
     "New York",
     "3 months"],
    # Upper-case extension, governing law written as "[]", notice empty
    ["COHERUS_Development Agreement.PDF",
     'Bioeq IP, AG ("Bioeq"); Coherus BioSciences, Inc. ("Licensee")',
     "[]",
     ""],
    # Shortened from the real Armstrong row: comma before the alias, a bracket that
    # is not an alias, and a group alias at the end that names no party
    ["Armstrong_Intellectual Property Agreement.pdf",
     'Armstrong Flooring, Inc. ("Seller"); AFI Licensing LLC, ("Licensing"); '
     'AHF Holding, Inc. (formerly known as Tarzan HoldCo, Inc.)("Buyer"); '
     '(each of Arizona and the Buyer Entities, a "Party")',
     "Delaware",
     ""],
]


@pytest.fixture
def csv_path(tmp_path):
    """A three-row CSV in the format of master_clauses.csv."""
    path = tmp_path / "master_clauses.csv"
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(_HEADER)
        writer.writerows(_ROWS)
    return path


def test_clean_answer_keeps_text():
    assert _clean_answer(" New York ") == "New York"


@pytest.mark.parametrize("cell", ["", "   ", "[]"])
def test_clean_answer_returns_none_for_no_answer(cell):
    assert _clean_answer(cell) is None


def test_parse_parties_removes_aliases():
    cell = 'Vayyar Imaging Ltd. ("Supplier"); IndeLiving Holdings, Inc. ("Reseller")'
    assert _parse_parties(cell) == ["Vayyar Imaging Ltd.", "IndeLiving Holdings, Inc."]


def test_parse_parties_handles_armstrong_row():
    assert _parse_parties(_ROWS[2][1]) == ["Armstrong Flooring, Inc.", "AFI Licensing LLC", "AHF Holding, Inc."]


def test_parse_parties_without_answer_is_empty_list():
    assert _parse_parties("") == []


def test_load_labels_reads_every_row(csv_path):
    assert len(load_labels(csv_path)) == 3


def test_load_labels_returns_clean_values(csv_path):
    labels = load_labels(csv_path)[_filename_key("Healthcare_Reseller Agreement.pdf")]
    assert labels == GoldLabels(
        parties=["Vayyar Imaging Ltd.", "IndeLiving Holdings, Inc."],
        governing_law="New York",
        notice="3 months",
    )


def test_load_labels_maps_both_empty_forms_to_none(csv_path):
    labels = load_labels(csv_path)[_filename_key("COHERUS_Development Agreement.PDF")]
    assert labels.governing_law is None
    assert labels.notice is None


def test_filename_key_ignores_extension_case():
    assert _filename_key("Contract.PDF") == _filename_key("Contract.pdf")


def test_filename_key_ignores_stray_quote():
    assert _filename_key("Contract.pdf'") == _filename_key("Contract.pdf")