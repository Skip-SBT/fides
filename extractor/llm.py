"""LLM calls. The only module that knows which provider is used. (Blocks 2-3)"""
import functools
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai import errors

from extractor.schema import Extraction

_MAX_ATTEMPTS = 4
_RETRY_PAUSE_SECONDS = 5
_MODEL = 'gemini-helium'
_INSTRUCTIONS = """Extract the fields defined in the response schema from the contract below.
Each page of the contract starts with a marker such as [Page 3]; the markers are not part of the contract.

Rules:
- Use only what the contract states. Do not guess and do not use outside knowledge.
- If the contract does not state a term, set found to false and set value and quote to null.
- If found is true, quote must be copied word for word from one continuous passage of the contract:
  no omissions, no ellipses, no corrected typos, and no page markers.
- Keep value short: just the answer, without explanation."""


def format_pages(pages: list[str]) -> str:
    """Join pages into one string, each page marked with its number."""
    parts = []
    for number, text in enumerate(pages, start=1):
        parts.append(f"[Page {number}]\n{text}")
    return "\n\n".join(parts)

@functools.cache
def _create_client() -> genai.Client:
    """Send one prompt to the model and return its client."""
    load_dotenv()
    return genai.Client()

def build_prompt(pages: list[str]) -> str:
    """Return the full extraction prompt: instructions plus the marked pages."""
    return f"{_INSTRUCTIONS}\n\n{format_pages(pages)}"

def extract(pages: list[str]) -> Extraction:
    """Extract the three fields from a contract and return them validated."""
    built_prompt = build_prompt(pages)
    json_answer = _generate_json(built_prompt)
    return Extraction.model_validate_json(json_answer)

def _generate_json(prompt: str) -> str:
    """Send the prompt and return the raw JSON text."""
    config = types.GenerateContentConfig(response_mime_type="application/json",
                                         response_json_schema=Extraction.model_json_schema())
    client = _create_client()
    for attempt in range(1, _MAX_ATTEMPTS + 1):
        try:
            result = client.models.generate_content(model=_MODEL, contents=prompt, config=config)
            break  # success: leave the loop
        except errors.ServerError:
            if attempt == _MAX_ATTEMPTS:
                raise

            time.sleep(_RETRY_PAUSE_SECONDS * attempt)

    if result.text is None:
        raise RuntimeError("Model returned no text")
    return result.text
