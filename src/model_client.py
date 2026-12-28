"""Model-agnostic chat interface; Ollama is the first backend."""

from typing import Protocol

import requests

import config


class ModelClient(Protocol):
    """Any backend that can turn chat messages into a reply."""

    def chat(self, messages: list[dict]) -> str:
        ...


class OllamaClient:
    def __init__(self, model: str, base_url: str) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")

    def chat(self, messages: list[dict]) -> str:
        response = requests.post(
            f"{self.base_url}/api/chat",
            json={
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0.2, "num_ctx": 8192},
            },
            timeout=120,
        )
        response.raise_for_status()
        data = response.json()
        return data["message"]["content"]


def get_model_client() -> ModelClient:
    if config.MODEL_PROVIDER == "ollama":
        return OllamaClient(
            model=config.OLLAMA_MODEL,
            base_url=config.OLLAMA_BASE_URL,
        )
    raise ValueError(f"Unknown MODEL_PROVIDER: {config.MODEL_PROVIDER}")