"""Model-agnostic chat interface; Ollama is the first backend."""

import json
from dataclasses import dataclass, field
from typing import Protocol

import requests

import config


@dataclass
class ToolCall:
    name: str
    arguments: dict


@dataclass
class ModelResponse:
    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw_message: dict = field(default_factory=dict)


class ModelClient(Protocol):
    """Any backend that can turn chat messages into a reply."""

    def chat(self, messages: list[dict]) -> str:
        ...

    def chat_with_tools(
        self, messages: list[dict], tools: list[dict]
    ) -> ModelResponse:
        ...


class OllamaClient:
    def __init__(self, model: str, base_url: str) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")

    def _post_chat(self, messages: list[dict], tools: list[dict] | None) -> dict:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0.2, "num_ctx": 8192},
        }
        if tools:
            payload["tools"] = tools
        response = requests.post(
            f"{self.base_url}/api/chat",
            json=payload,
            timeout=120,
        )
        response.raise_for_status()
        return response.json()

    def chat(self, messages: list[dict]) -> str:
        data = self._post_chat(messages, tools=None)
        return data["message"]["content"]

    def chat_with_tools(
        self, messages: list[dict], tools: list[dict]
    ) -> ModelResponse:
        data = self._post_chat(messages, tools=tools)
        message = data.get("message") or {}
        tool_calls = []
        for call in message.get("tool_calls") or []:
            function = call.get("function") or {}
            arguments = function.get("arguments") or {}
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    arguments = {"_raw": arguments}
            tool_calls.append(
                ToolCall(name=function.get("name", ""), arguments=arguments)
            )
        return ModelResponse(
            content=message.get("content") or "",
            tool_calls=tool_calls,
            raw_message=message,
        )


def get_model_client() -> ModelClient:
    if config.MODEL_PROVIDER == "ollama":
        return OllamaClient(
            model=config.OLLAMA_MODEL,
            base_url=config.OLLAMA_BASE_URL,
        )
    raise ValueError(f"Unknown MODEL_PROVIDER: {config.MODEL_PROVIDER}")