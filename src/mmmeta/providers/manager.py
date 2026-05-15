from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from mmmeta.providers.base import LLMProvider, ProviderError
from mmmeta.providers.openai_compatible import OpenAICompatibleProvider
from mmmeta.schemas.providers import ProviderConfig


class ProviderManager:
    def __init__(self, configs: Iterable[ProviderConfig]) -> None:
        ordered = sorted(configs, key=lambda config: config.priority)
        self.providers: dict[str, LLMProvider] = {
            config.name: OpenAICompatibleProvider(config) for config in ordered if config.enabled
        }

    def names(self) -> list[str]:
        return list(self.providers.keys())

    async def chat_with_fallback(
        self,
        prompt: str,
        preferred: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        ordered_names = self.names()
        if preferred and preferred in self.providers:
            ordered_names = [preferred, *[name for name in ordered_names if name != preferred]]
        errors: list[str] = []
        for name in ordered_names:
            provider = self.providers[name]
            try:
                return await provider.chat(prompt, metadata=metadata)
            except ProviderError as exc:
                errors.append(str(exc))
        raise ProviderError("; ".join(errors) if errors else "No providers configured")

    async def embeddings(self, texts: list[str], preferred: str | None = None) -> list[list[float]]:
        if preferred and preferred in self.providers:
            return await self.providers[preferred].embeddings(texts)
        if not self.providers:
            raise ProviderError("No providers configured")
        first = next(iter(self.providers.values()))
        return await first.embeddings(texts)

