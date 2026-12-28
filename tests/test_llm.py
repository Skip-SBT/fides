"""Tests for extractor.llm. No API calls."""

from extractor.llm import format_pages


def test_format_pages_marks_each_page_with_its_number():
    assert format_pages(["a", "b"]) == "[Page 1]\na\n\n[Page 2]\nb"