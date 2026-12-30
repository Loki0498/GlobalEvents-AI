"""The only file that talks to Gemini."""

import json
import logging
import time

import streamlit as st

MODEL = "gemini-3.5-flash-lite"
TIMEOUT_SECONDS = 15
WAIT_BEFORE_RETRY = 1.5


class AIUnavailable(Exception):
    """Gemini could not answer. The app carries on without it."""


def api_key() -> str | None:
    """Read the private key. Return None when there isn't one."""
    try:
        return st.secrets.get("GEMINI_API_KEY") or None
    except Exception:  # Streamlit raises different errors for missing and broken files.
        return None


def _call_gemini(key: str, instructions: str, prompt: str, schema: dict) -> str | None:
    """Call Gemini. Try once more if Google's server has a short problem."""
    from google import genai
    from google.genai import errors, types

    config = types.GenerateContentConfig(
        system_instruction=instructions,
        response_mime_type="application/json",
        response_json_schema=schema,
    )
    options = types.HttpOptions(timeout=TIMEOUT_SECONDS * 1000)
    with genai.Client(api_key=key, http_options=options) as client:
        try:
            reply = client.models.generate_content(model=MODEL, contents=prompt, config=config)
        except errors.ServerError:
            time.sleep(WAIT_BEFORE_RETRY)
            reply = client.models.generate_content(model=MODEL, contents=prompt, config=config)
        return reply.text


def ask_json(instructions: str, prompt: str, schema: dict) -> dict:
    """Send one question to Gemini and return its reply as a dictionary."""
    key = api_key()
    if not key:
        raise AIUnavailable("No API key")
    try:
        text = _call_gemini(key, instructions, prompt, schema)
        result = json.loads(text or "")
    except Exception as error:
        # Log the kind of error only, so a key can never reach the log.
        logging.warning("Gemini did not answer: %s", type(error).__name__)
        raise AIUnavailable("Gemini did not answer") from None
    if not isinstance(result, dict):
        raise AIUnavailable("Gemini sent an unexpected reply")
    return result
