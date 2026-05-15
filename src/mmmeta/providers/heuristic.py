from __future__ import annotations

from hashlib import sha256
from typing import Any

from mmmeta.providers.base import LLMProvider


class HeuristicProvider(LLMProvider):
    async def chat(self, prompt: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        summary = prompt[:320].strip().replace("\n", " ")
        if metadata:
            keys = ", ".join(sorted(metadata.keys()))
            summary = f"{summary} | context keys: {keys}"
        return {
            "provider_name": self.config.name,
            "model_name": self.config.model,
            "content": summary or "No textual context available.",
            "usage": {"prompt_tokens_estimate": max(1, len(prompt.split()))},
        }

    async def embeddings(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            digest = sha256(text.encode("utf-8")).digest()
            expanded = list(digest) * 2
            vectors.append([value / 255.0 for value in expanded[:32]])
        return vectors

