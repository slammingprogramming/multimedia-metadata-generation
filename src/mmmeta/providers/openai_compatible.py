from __future__ import annotations

import os
from hashlib import sha256
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from mmmeta.core.metrics import provider_requests
from mmmeta.providers.base import LLMProvider, ProviderError


class OpenAICompatibleProvider(LLMProvider):
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    async def chat(self, prompt: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        headers = {"Content-Type": "application/json"}
        if self.config.api_key_env:
            api_key = os.getenv(self.config.api_key_env)
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
        payload: dict[str, Any] = {
            "model": self.config.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You generate structured metadata. Return plain JSON when asked.",
                },
                {"role": "user", "content": prompt},
            ],
        }
        if metadata:
            payload["metadata"] = metadata
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(f"{self.config.base_url}/chat/completions", json=payload, headers=headers)
        if response.status_code >= 400:
            provider_requests.labels(provider=self.config.name, status="error").inc()
            raise ProviderError(f"{self.config.name} returned {response.status_code}: {response.text}")
        provider_requests.labels(provider=self.config.name, status="ok").inc()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return {"provider_name": self.config.name, "model_name": self.config.model, "content": content, "raw": data}

    async def embeddings(self, texts: list[str]) -> list[list[float]]:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                f"{self.config.base_url}/embeddings",
                json={"model": self.config.model, "input": texts},
            )
        if response.status_code >= 400:
            return [self._fallback_embedding(text) for text in texts]
        data = response.json()
        return [item["embedding"] for item in data.get("data", [])]

    def _fallback_embedding(self, text: str, dimensions: int = 32) -> list[float]:
        digest = sha256(text.encode("utf-8")).digest()
        values = list(digest) * ((dimensions // len(digest)) + 1)
        return [value / 255.0 for value in values[:dimensions]]

