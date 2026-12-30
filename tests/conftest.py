"""No test may use a real key or the internet."""

import pytest

from core import ai


@pytest.fixture(autouse=True)
def no_real_key(monkeypatch):
    monkeypatch.setattr(ai, "api_key", lambda: None)


@pytest.fixture
def fake_gemini(monkeypatch):
    """Pretend to be Gemini. Set reply to a dictionary, or to an error to raise."""

    class Fake:
        reply = {"found": True, "answer": "", "sources": [1]}
        prompts = []

        def __call__(self, instructions, prompt, schema):
            self.prompts.append(prompt)
            if isinstance(self.reply, Exception):
                raise self.reply
            return self.reply

    fake = Fake()
    fake.prompts = []
    monkeypatch.setattr(ai, "api_key", lambda: "not-a-real-key")
    monkeypatch.setattr(ai, "ask_json", fake)
    return fake
