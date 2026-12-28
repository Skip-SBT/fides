"""LLM calls. The only module that knows which provider is used. (Blocks 2-3)"""
from dotenv import load_dotenv
from google import genai
from google.genai import types

_MODEL = 'gemini-helium'
_EXAMPLE_PROMPT = "Give me the following information out of the text in plain text: parties, governing law, notice period"

def format_pages(pages: list[str]) -> str:
    """Join pages into one string, each page marked with its number."""
    parts = []
    for number, text in enumerate(pages, start=1):
        parts.append(f"[Page {number}]\n{text}")
    return "\n\n".join(parts)


def complete(prompt: str, temperature: float | None = None) -> str:
    """Send one prompt to the model and return its text answer."""
    load_dotenv()
    client = genai.Client()
    config = None
    if temperature is not None:
        config = types.GenerateContentConfig(temperature=temperature)
    result = client.models.generate_content(model=_MODEL, contents=prompt, config=config)
    if result.text is None:
        raise RuntimeError("Model returned no text")
    return result.text
