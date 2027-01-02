"""Gold labels from CUAD's master_clauses.csv. (Block 6.1)

The CSV has one row per contract. Each category has two columns: the labelled
clause text and a short answer. Only the short answers are used here.
"""
import csv
from dataclasses import dataclass

from pathlib import Path

# Column names exactly as they appear in the CSV header.
# The space after the hyphen in the notice column is in the original file.
_COL_FILENAME = "Filename"
_COL_PARTIES = "Parties-Answer"
_COL_GOVERNING_LAW = "Governing Law-Answer"
_COL_NOTICE = "Notice Period To Terminate Renewal- Answer"


@dataclass(frozen=True)
class GoldLabels:
    """The reference answers for one contract."""
    parties: list[str]          # names only, aliases removed; [] if none labelled
    governing_law: str | None   # None if not labelled
    notice: str | None          # raw answer text; parsing to days comes in Block 6.3


def _clean_answer(cell: str) -> str | None:
    """Return the answer text, or None if the cell means "no answer".

    CUAD writes "no answer" in two ways: an empty cell and the text "[]".
    """
    cleaned_cell = cell.strip()
    if cleaned_cell == "" or cleaned_cell == "[]":
        return None
    return cleaned_cell


def _parse_parties(cell: str) -> list[str]:
    """Return the party names from a Parties-Answer cell, without aliases.

    Example cell:
        Vayyar Imaging Ltd. ("Supplier"); IndeLiving Holdings, Inc. ("Reseller")
    Expected:
        ["Vayyar Imaging Ltd.", "IndeLiving Holdings, Inc."]
    """
    answer = _clean_answer(cell)
    if answer is None:
        return []
    names = []

    i = 0
    for party in answer.split(";"):
        name = party.split("(")[0].strip(" ,")
        if name:
            names.append(name)
    return names

def _filename_key(filename: str) -> str:
    """Return the form of a filename used as dictionary key.lower case, stray spaces and quotes at the ends removed."""
    return filename.strip(" '").lower()


def load_labels(csv_path: Path) -> dict[str, GoldLabels]:
    """Return the filename as dictionary key: lower case, stray spaces and quotes at the ends removed."""
    labels = {}
    with open(csv_path, encoding="utf-8", newline="") as csv_file:
        for row in csv.DictReader(csv_file):
            key = _filename_key(row[_COL_FILENAME])
            labels[key] = GoldLabels(
                parties=_parse_parties(row[_COL_PARTIES]),
                governing_law=_clean_answer(row[_COL_GOVERNING_LAW]),
                notice=_clean_answer(row[_COL_NOTICE]),
            )

    return labels
