import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import model_client


class FakeResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return {"message": {"role": "assistant", "content": "hello"}}

class FakeToolResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return {
            "message": {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "function": {
                            "name": "get_top_candidates",
                            "arguments": {"limit": 5},
                        }
                    }
                ],
            }
        }


def test_ollama_client_parses_tool_calls(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout):
        captured["json"] = json
        return FakeToolResponse()

    monkeypatch.setattr(model_client.requests, "post", fake_post)

    client = model_client.OllamaClient("test-model", "http://localhost:11434")
    response = client.chat_with_tools(
        [{"role": "user", "content": "What looks good?"}],
        tools=[{"type": "function", "function": {"name": "get_top_candidates"}}],
    )

    assert captured["json"]["tools"]
    assert response.tool_calls[0].name == "get_top_candidates"
    assert response.tool_calls[0].arguments == {"limit": 5}
def test_ollama_client_chat(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout):
        captured["url"] = url
        captured["json"] = json
        return FakeResponse()

    monkeypatch.setattr(model_client.requests, "post", fake_post)

    client = model_client.OllamaClient("test-model", "http://localhost:11434/")
    reply = client.chat([{"role": "user", "content": "hi"}])

    assert reply == "hello"
    assert captured["url"] == "http://localhost:11434/api/chat"
    assert captured["json"]["model"] == "test-model"
    assert captured["json"]["stream"] is False
    assert captured["json"]["options"] == {"temperature": 0.2, "num_ctx": 8192}

class FakeToolResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return {
            "message": {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "function": {
                            "name": "get_top_candidates",
                            "arguments": {"limit": 5},
                        }
                    }
                ],
            }
        }


def test_ollama_client_parses_tool_calls(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout):
        captured["json"] = json
        return FakeToolResponse()

    monkeypatch.setattr(model_client.requests, "post", fake_post)

    client = model_client.OllamaClient("test-model", "http://localhost:11434")
    response = client.chat_with_tools(
        [{"role": "user", "content": "What looks good?"}],
        tools=[{"type": "function", "function": {"name": "get_top_candidates"}}],
    )

    assert captured["json"]["tools"]
    assert response.tool_calls[0].name == "get_top_candidates"
    assert response.tool_calls[0].arguments == {"limit": 5}

def test_openrouter_client_parses_tool_call(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {
                                    "id": "call_123",
                                    "type": "function",
                                    "function": {
                                        "name": "get_top_candidates",
                                        "arguments": '{"limit": 5}',
                                    },
                                }
                            ],
                        }
                    }
                ]
            }

    def fake_post(url, headers, json, timeout):
        captured["url"] = url
        captured["headers"] = headers
        captured["payload"] = json
        return FakeResponse()

    monkeypatch.setattr(model_client.requests, "post", fake_post)

    client = model_client.OpenAICompatibleClient(
        model="google/gemini-4-hydrogen",
        api_key="test-key",
        base_url="https://openrouter.ai/api/v1",
        provider_name="OpenRouter",
    )
    response = client.chat_with_tools(
        [{"role": "user", "content": "Top candidates?"}],
        tools=[{"type": "function", "function": {"name": "x"}}],
    )

    assert captured["url"] == (
        "https://openrouter.ai/api/v1/chat/completions"
    )
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert response.tool_calls[0].name == "get_top_candidates"
    assert response.tool_calls[0].arguments == {"limit": 5}
    assert response.tool_calls[0].id == "call_123"

def test_get_model_client_provider_override(monkeypatch):
    monkeypatch.setattr(model_client.config, "OPENROUTER_API_KEY", "test-key")

    ollama = model_client.get_model_client(
        provider="ollama",
        model="qwen2.5:7b",
    )
    openrouter = model_client.get_model_client(
        provider="openrouter",
        model="google/gemini-4-hydrogen",
    )

    assert isinstance(ollama, model_client.OllamaClient)
    assert ollama.model == "qwen2.5:7b"
    assert isinstance(
        openrouter,
        model_client.OpenAICompatibleClient,
    )
    assert openrouter.model == "google/gemini-4-hydrogen"