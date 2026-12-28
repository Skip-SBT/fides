"""Tests for extractor.llm. No API calls: the model response is faked."""

import json
from types import SimpleNamespace

import pytest
from google.genai import errors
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


# --- Retry on server errors (fake client, no waiting) ---


def _server_error() -> errors.ServerError:
    return errors.ServerError(503, {"error": {"code": 503, "message": "high demand", "status": "UNAVAILABLE"}})


class _FakeClient:
    """Stands in for genai.Client: fails a set number of times, then answers."""

    def __init__(self, failures: int, error: Exception | None = None):
        self.calls = 0
        self._failures = failures
        self._error = error or _server_error()
        self.models = self  # so that client.models.generate_content(...) works

    def generate_content(self, **kwargs):
        self.calls += 1
        if self.calls <= self._failures:
            raise self._error
        return SimpleNamespace(text=FAKE_RESPONSE)


def _use_fake_client(monkeypatch, client: _FakeClient) -> list[float]:
    """Install the fake client and record the pauses instead of sleeping."""
    pauses: list[float] = []
    monkeypatch.setattr(llm, "_create_client", lambda: client)
    monkeypatch.setattr(llm.time, "sleep", pauses.append)
    return pauses


def test_generate_json_returns_text_without_retry_when_call_succeeds(monkeypatch):
    client = _FakeClient(failures=0)
    pauses = _use_fake_client(monkeypatch, client)

    assert llm._generate_json("prompt") == FAKE_RESPONSE
    assert client.calls == 1
    assert pauses == []


def test_generate_json_retries_after_server_errors(monkeypatch):
    client = _FakeClient(failures=2)
    pauses = _use_fake_client(monkeypatch, client)

    assert llm._generate_json("prompt") == FAKE_RESPONSE
    assert client.calls == 3
    assert len(pauses) == 2
    assert pauses[1] > pauses[0]  # the pause grows


def test_generate_json_gives_up_with_the_original_error(monkeypatch):
    client = _FakeClient(failures=99)
    _use_fake_client(monkeypatch, client)

    with pytest.raises(errors.ServerError, match="503"):
        llm._generate_json("prompt")
    assert client.calls == llm._MAX_ATTEMPTS


def test_generate_json_does_not_retry_client_errors(monkeypatch):
    bad_request = errors.ClientError(400, {"error": {"code": 400, "message": "bad", "status": "INVALID_ARGUMENT"}})
    client = _FakeClient(failures=99, error=bad_request)
    pauses = _use_fake_client(monkeypatch, client)

    with pytest.raises(errors.ClientError):
        llm._generate_json("prompt")
    assert client.calls == 1
    assert pauses == []
