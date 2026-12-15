"""Model adapters. Hosted and local models share one interface: complete(system, user) -> str."""
from __future__ import annotations

import json
import os
import urllib.request


class Provider:
    is_local = False

    def complete(self, system: str, user: str) -> str:  # pragma: no cover - interface
        raise NotImplementedError


class AnthropicProvider(Provider):
    def __init__(self, model: str, api_key: str | None = None, base_url: str = "https://api.anthropic.com"):
        self.model = model
        self.api_key = api_key or os.environ["ANTHROPIC_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def complete(self, system: str, user: str) -> str:
        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }
        req = urllib.request.Request(
            f"{self.base_url}/v1/messages",
            data=json.dumps(payload).encode(),
            headers={
                "content-type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
            },
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read())
        return "".join(block.get("text", "") for block in data.get("content", []))


class OpenAICompatibleProvider(Provider):
    """Works with hosted OpenAI-compatible APIs and local servers (Ollama, llama.cpp, LM Studio, vLLM)."""

    def __init__(self, model: str, base_url: str, api_key: str | None = None):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or os.environ.get("SMB_API_KEY", "")
        host = self.base_url.split("//", 1)[-1].split("/", 1)[0].split(":", 1)[0]
        self.is_local = host in {"localhost", "127.0.0.1", "::1"}

    def complete(self, system: str, user: str) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.2,
        }
        headers = {"content-type": "application/json"}
        if self.api_key:
            headers["authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=json.dumps(payload).encode(), headers=headers
        )
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"]["content"]


def from_env() -> Provider:
    kind = os.environ.get("SMB_PROVIDER", "openai_compatible")
    model = os.environ["SMB_MODEL"]
    if kind == "anthropic":
        return AnthropicProvider(model)
    if kind == "openai_compatible":
        return OpenAICompatibleProvider(model, os.environ.get("SMB_BASE_URL", "http://localhost:11434/v1"))
    raise ValueError(f"unknown SMB_PROVIDER {kind!r}")
