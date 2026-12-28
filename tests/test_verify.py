"""Tests for extractor.verify. No API calls."""

import pytest

from extractor.verify import Verification, verify

PAGES = [
    "This Agreement is made between Alpha Ltd. and Beta Inc.",
    "This Agreement shall be governed by the laws\nof the State of New York.",
    "Either Party may terminate upon thirty (30) days\u2019 written notice.",
]


# --- Exact matches ---


def test_exact_quote_on_first_page():
    assert verify("between Alpha Ltd. and Beta Inc.", PAGES) == Verification(page=1, level="exact")


def test_exact_quote_on_later_page_returns_its_number():
    assert verify("of the State of New York", PAGES) == Verification(page=2, level="exact")


def test_first_matching_page_is_returned_when_quote_repeats():
    pages = ["Alpha Ltd.", "Alpha Ltd."]
    assert verify("Alpha Ltd.", pages) == Verification(page=1, level="exact")


# --- Normalised matches ---


def test_quote_differing_only_in_line_breaks_is_normalised_match():
    # The page has a line break where the model's quote has a space.
    result = verify("governed by the laws of the State of New York", PAGES)
    assert result == Verification(page=2, level="normalised")


def test_quote_differing_only_in_quote_style_is_normalised_match():
    # The page has a curly apostrophe, the model's quote a straight one.
    result = verify("thirty (30) days' written notice", PAGES)
    assert result == Verification(page=3, level="normalised")


def test_quote_differing_only_in_case_is_normalised_match():
    result = verify("THIS AGREEMENT IS MADE BETWEEN ALPHA LTD.", PAGES)
    assert result == Verification(page=1, level="normalised")


def test_exact_match_on_later_page_beats_normalised_match_on_earlier_page():
    pages = [
        "governed by the laws\nof New York",  # matches only after normalising
        "governed by the laws of New York",  # matches exactly
    ]
    assert verify("governed by the laws of New York", pages) == Verification(page=2, level="exact")


# --- Quotes that continue on the next page ---


def test_quote_spanning_two_pages_is_found_on_the_page_where_it_starts():
    pages = ["Preamble.", "either Party may terminate", "upon written notice", "Signatures."]
    result = verify("either Party may terminate upon written notice", pages)
    assert result == Verification(page=2, level="normalised")


def test_single_page_match_beats_spanning_match_on_earlier_pages():
    pages = [
        "may terminate",
        "upon notice",
        "may terminate upon notice",
    ]
    assert verify("may terminate upon notice", pages) == Verification(page=3, level="exact")


def test_quote_spanning_non_adjacent_pages_is_not_found():
    pages = ["either Party may terminate", "Unrelated page.", "upon written notice"]
    assert verify("either Party may terminate upon written notice", pages) is None


def test_quote_spanning_three_pages_is_not_found():
    # Known limit: only two adjacent pages are joined.
    pages = ["either Party", "may terminate", "upon written notice"]
    assert verify("either Party may terminate upon written notice", pages) is None


def test_spanning_match_on_last_page_does_not_fail():
    # The last page has no next page to join with.
    pages = ["Alpha", "Beta"]
    assert verify("Beta Gamma", pages) is None


# --- No match ---


def test_quote_not_in_document_returns_none():
    assert verify("governed by the laws of the State of Delaware", PAGES) is None


def test_quote_with_changed_number_returns_none():
    # Normalisation must not hide a changed fact.
    assert verify("thirty (60) days' written notice", PAGES) is None


@pytest.mark.parametrize("quote", ["", "   ", "\n"])
def test_empty_or_blank_quote_returns_none(quote):
    assert verify(quote, PAGES) is None


def test_no_pages_returns_none():
    assert verify("anything", []) is None


# --- The result object ---


def test_verification_cannot_be_changed_after_creation():
    result = Verification(page=1, level="exact")
    with pytest.raises(AttributeError):
        result.page = 2
