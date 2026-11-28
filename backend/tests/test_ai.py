import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

from app.ai.mock import MockProvider
from app.main import create_app

PROMPT = "Demo: I need 8 disposable pads in Santa Cruz and have ₡2,000."
BODY = {"message": PROMPT}
PATH = "/api/v1/chat"
DATA = {
    "product_preference": "disposable",
    "budget_crc": 2000,
    "region_id": "sample-santa-cruz",
    "care_access": None,
    "quantity": 8,
    "clarifying_question": None,
}


@pytest.fixture
def mock_http():
    pending, calls = [], []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_POST(self):
            calls.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            status, reply, delay = pending.pop(0)
            time.sleep(delay)
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            try:
                self.wfile.write(json.dumps(reply).encode())
            except OSError:
                pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/custom/v1", pending, calls
        finally:
            server.shutdown()
            worker.join()


def chat_reply(content):
    return {"choices": [{"message": {"role": "assistant", "content": content}}]}


def test_configurable_sdk_endpoint_and_structured_mode_fallback(settings, mock_http):
    origin, pending, calls = mock_http
    pending.extend(
        [
            (400, {"error": {"message": "unsupported format"}}, 0),
            (200, chat_reply(json.dumps(DATA)), 0),
        ]
    )
    configured = settings.model_copy(
        update={
            "ai_enabled": True,
            "ai_base_url": origin,
            "ai_model": "a-custom-model",
            "ai_api_key": type(settings.ai_api_key)("local-test"),
            "ai_structured_output": "json_object",
        }
    )
    with TestClient(create_app(configured)) as api:
        response = api.post(PATH, json=BODY)
    assert response.json()["preferences"] == DATA
    assert response.json()["status"] == "extracted"
    assert [path for path, _payload in calls] == ["/custom/v1/chat/completions"] * 2
    assert calls[0][1]["response_format"] == {"type": "json_object"}
    assert "response_format" not in calls[1][1]
    assert calls[1][1]["model"] == "a-custom-model" and "tools" not in calls[1][1]


def test_invalid_output_repair_and_private_input_never_forwarded(settings):
    mock = MockProvider("not JSON", json.dumps(DATA))
    with TestClient(create_app(settings, mock)) as api:
        private = api.post(PATH, json={"message": "A non-sample message"})
        assert private.json()["status"] == "manual" and not mock.calls
        result = api.post(PATH, json=BODY).json()
    assert result["preferences"] == DATA and len(mock.calls) == 2
    invalid = MockProvider(json.dumps({**DATA, "unknown_field": True}), "still invalid")
    with TestClient(create_app(settings, invalid)) as api:
        assert api.post(PATH, json=BODY).json()["status"] == "manual"


def test_timeout_and_disabled_no_key(settings, mock_http, api):
    origin, pending, _calls = mock_http
    pending.append((200, chat_reply(json.dumps(DATA)), 0.3))
    configured = settings.model_copy(
        update={
            "ai_enabled": True,
            "ai_base_url": origin,
            "ai_model": "timeout-model",
            "ai_api_key": type(settings.ai_api_key)("local-test"),
            "ai_timeout_seconds": 0.1,
            "ai_max_retries": 0,
        }
    )
    with TestClient(create_app(configured)) as timeout_api:
        forced = timeout_api.post(PATH, json=BODY, headers={"Accept-Language": "en"})
    assert forced.json()["message"] == "You can continue with the form."
    assert api.post(PATH, json=BODY).json()["status"] == "manual"
    assert api.get("/api/v1/products").status_code == 200
