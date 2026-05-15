from __future__ import annotations

from abc import ABC, abstractmethod


class VectorStore(ABC):
    @abstractmethod
    async def upsert(
        self,
        asset_id: str | None,
        reference_type: str,
        reference_id: str,
        content: str,
        vector: list[float],
        provider_name: str,
        model_name: str,
    ) -> str:
        raise NotImplementedError

    @abstractmethod
    async def search(self, query_vector: list[float], limit: int = 10) -> list[dict[str, object]]:
        raise NotImplementedError

