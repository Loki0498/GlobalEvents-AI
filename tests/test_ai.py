"""Check the real Gemini code against a small local server. No internet is used."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from google import genai

from core import ai


@pytest.fixture
def local_gemini(monkeypatch):
    class Handler(BaseHTTPRequestHandler):
        status, text, request, calls, failures = 200, '{"found": true}', {}, 0, 0

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            Handler.request = {"path": self.path, "body": json.loads(body)}
            Handler.calls += 1
            status = 503 if self.calls <= self.failures else self.status
            reply = {"candidates": [{"content": {"role": "model", "parts": [{"text": self.text}]},
                                     "finishReason": "STOP"}]}
            if status != 200:
                reply = {"error": {"code": status, "message": "secret-key", "status": "X"}}
            data = json.dumps(reply).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    real_client = genai.Client

    def client(api_key, http_options):
        http_options.base_url = f"http://127.0.0.1:{server.server_port}"
        return real_client(api_key=api_key, http_options=http_options)

    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setattr(genai, "Client", client)
    monkeypatch.setattr(ai, "api_key", lambda: "secret-key")
    monkeypatch.setattr(ai, "WAIT_BEFORE_RETRY", 0)
    yield Handler
    server.shutdown()
    server.server_close()


def test_request_has_the_model_rules_and_question(local_gemini):
    assert ai.ask_json("Be brief", "Why?", {"type": "object"}) == {"found": True}
    assert ai.MODEL in local_gemini.request["path"]
    body = json.dumps(local_gemini.request["body"])
    assert "Be brief" in body and "Why?" in body and "application/json" in body


@pytest.mark.parametrize("status, text", [(400, ""), (200, "not json"), (200, "[1]")])
def test_bad_replies_become_one_safe_error(local_gemini, caplog, status, text):
    local_gemini.status, local_gemini.text = status, text
    with pytest.raises(ai.AIUnavailable) as error:
        ai.ask_json("Be brief", "Why?", {"type": "object"})
    assert "secret-key" not in caplog.text + str(error.value)


def test_one_server_error_is_retried(local_gemini):
    local_gemini.failures = 1
    assert ai.ask_json("Be brief", "Why?", {"type": "object"}) == {"found": True}
    assert local_gemini.calls == 2


def test_two_server_errors_stop(local_gemini):
    local_gemini.failures = 5
    with pytest.raises(ai.AIUnavailable):
        ai.ask_json("Be brief", "Why?", {"type": "object"})
    assert local_gemini.calls == 2


def test_no_key_never_calls_gemini():
    with pytest.raises(ai.AIUnavailable):
        ai.ask_json("Be brief", "Why?", {})
