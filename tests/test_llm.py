"""Tests for extractor.llm. No API calls: the model response is faked."""

import json

import pytest
from pydantic import ValidationError

from extractor import llm
from extractor.llm import build_prompt, extract, format_pages
from extractor.schema import Extraction

FAKE_RESPONSE = json.dumps(
    {
        "parties": {
            "found": True,
            "value": "Alpha Ltd.; Beta Inc.",
            "quote": "between Alpha Ltd. and Beta Inc.",
        },
        "governing_law": {
            "found": True,
            "value": "New York",
            "quote": "governed by the laws of the State of New York",
        },
        "notice_to_terminate_renewal": {"found": False, "value": None, "quote": None},
    }
)


def test_format_pages_marks_each_page_with_its_number():
    assert format_pages(["a", "b"]) == "[Page 1]\na\n\n[Page 2]\nb"


def test_format_pages_keeps_line_breaks_inside_a_page():
    assert format_pages(["a\nb"]) == "[Page 1]\na\nb"


def test_format_pages_of_no_pages_is_empty():
    assert format_pages([]) == ""


def test_build_prompt_contains_the_marked_pages():
    prompt = build_prompt(["first page", "second page"])
    assert "[Page 1]\nfirst page" in prompt
    assert "[Page 2]\nsecond page" in prompt


def test_extract_returns_validated_extraction(monkeypatch):
    monkeypatch.setattr(llm, "_generate_json", lambda prompt: FAKE_RESPONSE)

    result = extract(["between Alpha Ltd. and Beta Inc."])

    assert isinstance(result, Extraction)
    assert result.parties.value == "Alpha Ltd.; Beta Inc."
    assert result.notice_to_terminate_renewal.found is False


def test_extract_sends_the_built_prompt_to_the_model(monkeypatch):
    seen = []

    def fake_generate(prompt):
        seen.append(prompt)
        return FAKE_RESPONSE

    monkeypatch.setattr(llm, "_generate_json", fake_generate)

    extract(["first page"])

    assert seen == [build_prompt(["first page"])]


def test_extract_rejects_response_that_breaks_the_schema(monkeypatch):
    broken = json.dumps({"parties": {"found": True, "value": None, "quote": None}})
    monkeypatch.setattr(llm, "_generate_json", lambda prompt: broken)

    with pytest.raises(ValidationError):
        extract(["some page"])
