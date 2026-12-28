"""Tests for extractor.schema. No API calls."""

import json

import pytest
from pydantic import ValidationError

from extractor.schema import ExtractedField, Extraction

FOUND = {"found": True, "value": "New York", "quote": "governed by the laws of the State of New York"}
NOT_FOUND = {"found": False, "value": None, "quote": None}


# --- ExtractedField: the two legal states ---


def test_found_field_with_value_and_quote_is_valid():
    field = ExtractedField(**FOUND)
    assert field.found is True
    assert field.value == "New York"
    assert field.quote == "governed by the laws of the State of New York"


def test_not_found_field_without_value_and_quote_is_valid():
    field = ExtractedField(**NOT_FOUND)
    assert field.found is False
    assert field.value is None
    assert field.quote is None


# --- ExtractedField: illegal states ---


@pytest.mark.parametrize(
    "data",
    [
        {"found": True, "value": None, "quote": "some quote"},  # found, but no value
        {"found": True, "value": "New York", "quote": None},  # found, but no quote
        {"found": True, "value": None, "quote": None},  # found, but nothing
        {"found": True, "value": "New York", "quote": "   "},  # found, but blank quote
        {"found": True, "value": "", "quote": "some quote"},  # found, but empty value
        {"found": False, "value": "New York", "quote": None},  # not found, but a value
        {"found": False, "value": None, "quote": "some quote"},  # not found, but a quote
    ],
)
def test_inconsistent_field_is_rejected(data):
    with pytest.raises(ValidationError):
        ExtractedField(**data)


def test_found_must_be_given():
    with pytest.raises(ValidationError):
        ExtractedField(value="New York", quote="some quote")


# --- Extraction: parsing a fake model response ---

FAKE_MODEL_RESPONSE = json.dumps(
    {
        "parties": {
            "found": True,
            "value": "Alpha Ltd.; Beta Inc.",
            "quote": "between Alpha Ltd. and Beta Inc.",
        },
        "governing_law": FOUND,
        "notice_to_terminate_renewal": NOT_FOUND,
    }
)


def test_extraction_parses_json_from_the_model():
    extraction = Extraction.model_validate_json(FAKE_MODEL_RESPONSE)

    assert extraction.parties.value == "Alpha Ltd.; Beta Inc."
    assert extraction.governing_law.found is True
    assert extraction.notice_to_terminate_renewal.found is False
    assert extraction.notice_to_terminate_renewal.quote is None


def test_extraction_rejects_response_with_a_missing_field():
    incomplete = json.dumps({"parties": FOUND, "governing_law": FOUND})
    with pytest.raises(ValidationError):
        Extraction.model_validate_json(incomplete)


def test_extraction_rejects_response_with_an_inconsistent_field():
    bad = json.dumps(
        {
            "parties": FOUND,
            "governing_law": FOUND,
            "notice_to_terminate_renewal": {"found": True, "value": "60 days", "quote": None},
        }
    )
    with pytest.raises(ValidationError):
        Extraction.model_validate_json(bad)


def test_extraction_rejects_text_that_is_not_json():
    with pytest.raises(ValidationError):
        Extraction.model_validate_json("Parties: Alpha Ltd. and Beta Inc.")


# --- The schema sent to the model ---


def test_every_field_has_a_description_for_the_model():
    schema = Extraction.model_json_schema()
    for name, prop in schema["properties"].items():
        assert prop.get("description"), f"{name} has no description"
    for name, prop in schema["$defs"]["ExtractedField"]["properties"].items():
        assert prop.get("description"), f"{name} has no description"
