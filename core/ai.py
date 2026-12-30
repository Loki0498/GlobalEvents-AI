"""The only file that talks to Gemini."""

import json
import logging

import streamlit as st

MODEL = "gemini-3.5-flash-lite"
TIMEOUT_SECONDS = 20


class AIUnavailable(Exception):
    """Gemini could not answer. The app carries on without it."""


def api_key() -> str | None:
    """Read the private key. Return None when there isn't one."""
    try:
        return st.secrets.get("GEMINI_API_KEY") or None
    except Exception:  # Streamlit raises different errors for missing and broken files.
        return None


def ask_json(instructions: str, prompt: str, schema: dict) -> dict:
    """Send one question to Gemini and return its reply as a dictionary."""
    key = api_key()
    if not key:
        raise AIUnavailable("No API key")
    try:
        from google import genai
        from google.genai import types

        with genai.Client(
            api_key=key, http_options=types.HttpOptions(timeout=TIMEOUT_SECONDS * 1000)
        ) as client:
            reply = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=instructions,
                    response_mime_type="application/json",
                    response_json_schema=schema,
                ),
            )
        result = json.loads(reply.text or "")
    except Exception as error:
        # Log the kind of error only, so a key can never reach the log.
        logging.warning("Gemini did not answer: %s", type(error).__name__)
        raise AIUnavailable("Gemini did not answer") from None
    if not isinstance(result, dict):
        raise AIUnavailable("Gemini sent an unexpected reply")
    return result
