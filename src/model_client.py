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
    id: str | None = None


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

class OpenAICompatibleClient:
    """Client for OpenAI-compatible chat-completions APIs."""

    def __init__(
        self,
        model: str,
        api_key: str,
        base_url: str,
        provider_name: str,
    ):
        if not api_key:
            raise ValueError(
                f"{provider_name} API key is not set. Add it to .env."
            )
        self.model = model
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.provider_name = provider_name

    def chat(self, messages: list[dict]) -> str:
        return self.chat_with_tools(messages, tools=[]).content

    def chat_with_tools(
        self,
        messages: list[dict],
        tools: list[dict],
    ) -> ModelResponse:
        payload = {
            "model": self.model,
            "messages": self._convert_messages(messages),
            "temperature": 0.2,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "X-OpenRouter-Title": "WoW AH Agent",
            },
            json=payload,
            timeout=120,
        )
        response.raise_for_status()
        data = response.json()

        if "error" in data:
            raise RuntimeError(
                f"{self.provider_name} error: {data['error']}"
            )

        message = data["choices"][0]["message"]
        tool_calls = []
        for raw_call in message.get("tool_calls") or []:
            function = raw_call.get("function") or {}
            arguments = function.get("arguments") or {}
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    arguments = {"_raw": arguments}
            tool_calls.append(
                ToolCall(
                    name=function.get("name", ""),
                    arguments=arguments,
                    id=raw_call.get("id"),
                )
            )

        return ModelResponse(
            content=message.get("content") or "",
            tool_calls=tool_calls,
            raw_message=message,
        )

    @staticmethod
    def _convert_messages(messages: list[dict]) -> list[dict]:
        converted = []
        pending_tool_ids = []

        for index, message in enumerate(messages):
            role = message.get("role")
            raw_tool_calls = message.get("tool_calls")

            if role == "assistant" and raw_tool_calls:
                tool_calls = []
                for call_index, raw_call in enumerate(raw_tool_calls):
                    function = raw_call.get("function") or raw_call
                    arguments = function.get("arguments") or {}
                    if not isinstance(arguments, str):
                        arguments = json.dumps(arguments)

                    call_id = (
                        raw_call.get("id")
                        or f"call_{index}_{call_index}"
                    )
                    pending_tool_ids.append(call_id)

                    converted_call = {
                        "id": call_id,
                        "type": "function",
                        "function": {
                            "name": function.get("name", ""),
                            "arguments": arguments,
                        },
                    }
                    if "extra_content" in raw_call:
                        converted_call["extra_content"] = raw_call[
                            "extra_content"
                        ]
                    tool_calls.append(converted_call)

                converted_message = {
                    "role": "assistant",
                    "content": message.get("content") or "",
                    "tool_calls": tool_calls,
                }
                if "extra_content" in message:
                    converted_message["extra_content"] = message[
                        "extra_content"
                    ]
                converted.append(converted_message)

            elif role == "tool":
                call_id = message.get("tool_call_id")
                if not call_id and pending_tool_ids:
                    call_id = pending_tool_ids.pop(0)
                converted.append(
                    {
                        "role": "tool",
                        "tool_call_id": call_id or f"call_{index}",
                        "content": message.get("content") or "",
                    }
                )

            else:
                converted.append(
                    {
                        "role": role,
                        "content": message.get("content") or "",
                    }
                )

        return converted

def get_model_client(
    provider: str | None = None,
    model: str | None = None,
):
    provider = (provider or config.MODEL_PROVIDER).lower()

    if provider == "ollama":
        return OllamaClient(
            model=model or config.OLLAMA_MODEL,
            base_url=config.OLLAMA_BASE_URL,
        )
    if provider == "openrouter":
        return OpenAICompatibleClient(
            model=model or config.OPENROUTER_MODEL,
            api_key=config.OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
            provider_name="OpenRouter",
        )
    raise ValueError(f"Unknown model provider: {provider}")