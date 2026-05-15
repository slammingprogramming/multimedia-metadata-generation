from __future__ import annotations

from typing import cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from mmmeta.core.utils import cosine_similarity
from mmmeta.models.entities import EmbeddingRecord
from mmmeta.vectorstores.base import VectorStore


class SQLiteVectorStore(VectorStore):
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self.session_factory = session_factory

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
        async with self.session_factory() as session:
            record = EmbeddingRecord(
                asset_id=asset_id,
                reference_type=reference_type,
                reference_id=reference_id,
                content=content,
                vector_json=vector,
                dimension=len(vector),
                provider_name=provider_name,
                model_name=model_name,
            )
            session.add(record)
            await session.commit()
            return record.id

    async def search(self, query_vector: list[float], limit: int = 10) -> list[dict[str, object]]:
        async with self.session_factory() as session:
            rows = (await session.execute(select(EmbeddingRecord))).scalars().all()
            ranked: list[dict[str, object]] = sorted(
                (
                    {
                        "embedding_id": row.id,
                        "asset_id": row.asset_id,
                        "reference_type": row.reference_type,
                        "reference_id": row.reference_id,
                        "score": cosine_similarity(query_vector, row.vector_json),
                        "content": row.content,
                    }
                    for row in rows
                ),
                key=lambda item: float(cast(float, item["score"])),
                reverse=True,
            )
            return ranked[:limit]
