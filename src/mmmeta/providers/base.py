from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from mmmeta.schemas.providers import ProviderConfig


class ProviderError(RuntimeError):
    """Raised when a provider call fails."""


class LLMProvider(ABC):
    def __init__(self, config: ProviderConfig) -> None:
        self.config = config

    @abstractmethod
    async def chat(self, prompt: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def embeddings(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError

    async def health(self) -> dict[str, Any]:
        return {"provider": self.config.name, "ok": True}
