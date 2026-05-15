from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

import yaml  # type: ignore[import-untyped]
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from mmmeta.core.application import AppContext
from mmmeta.core.metrics import asset_counter
from mmmeta.core.utils import flatten_text, guess_mime_type, media_type_from_suffix, sha256_file
from mmmeta.extractors.audio import parse_audio
from mmmeta.extractors.image import parse_image
from mmmeta.extractors.json_input import parse_json_metadata
from mmmeta.extractors.subtitles import parse_subtitle_file
from mmmeta.extractors.video import parse_video
from mmmeta.models.entities import MediaAsset
from mmmeta.schemas.metadata import (
    NormalizedAssetMetadata,
    ProcessingRecord,
    ProvenanceRecord,
    TimelineSegment,
)


async def ingest_paths(context: AppContext, paths: list[str], recursive: bool = True) -> list[MediaAsset]:
    ingested: list[MediaAsset] = []
    for raw_path in paths:
        path = Path(raw_path)
        candidates = path.rglob("*") if recursive and path.is_dir() else [path]
        for candidate in candidates:
            if not candidate.is_file():
                continue
            if candidate.suffix.lower() not in set(context.settings.ingest.supported_extensions):
                continue
            asset = await upsert_asset(context.session_factory, candidate)
            if asset is not None:
                ingested.append(asset)
                asset_counter.labels(media_type=asset.media_type).inc()
    return ingested


async def upsert_asset(
    session_factory: async_sessionmaker[AsyncSession],
    path: Path,
) -> MediaAsset | None:
    sha256 = sha256_file(path)
    async with session_factory() as session:
        existing = (await session.execute(select(MediaAsset).where(MediaAsset.path == str(path)))).scalar_one_or_none()
        if existing and existing.sha256 == sha256:
            return existing
        asset = existing or MediaAsset(
            path=str(path),
            sha256=sha256,
            mime_type=guess_mime_type(path),
            media_type=media_type_from_suffix(path),
            size_bytes=path.stat().st_size,
            mtime_epoch=path.stat().st_mtime,
        )
        asset.sha256 = sha256
        asset.mime_type = guess_mime_type(path)
        asset.media_type = media_type_from_suffix(path)
        asset.size_bytes = path.stat().st_size
        asset.mtime_epoch = path.stat().st_mtime
        session.add(asset)
        await session.commit()
        await session.refresh(asset)
        return asset


async def extract_and_normalize_asset(context: AppContext, asset_id: str) -> NormalizedAssetMetadata:
    async with context.session_factory() as session:
        asset = (await session.execute(select(MediaAsset).where(MediaAsset.id == asset_id))).scalar_one()
        path = Path(asset.path)
        metadata: dict[str, Any] = {}
        textual: dict[str, Any] = {}
        timelines: list[dict[str, Any]] = []
        if asset.media_type == "subtitle":
            result = parse_subtitle_file(path)
            metadata.update(result.metadata)
            textual["transcript"] = result.search_text
            timelines.extend(result.timelines)
        elif asset.media_type == "image":
            result = parse_image(path)
            metadata.update(result.metadata)
        elif asset.media_type == "audio":
            result = parse_audio(path)
            metadata.update(result.metadata)
        elif asset.media_type == "video":
            result = parse_video(path)
            metadata.update(result.metadata)
        elif path.suffix.lower() == ".json":
            result = parse_json_metadata(path)
            metadata.update(result.metadata)
        elif path.suffix.lower() in {".yaml", ".yml"}:
            metadata["yaml"] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        elif path.suffix.lower() == ".txt":
            textual["body"] = path.read_text(encoding="utf-8", errors="ignore")
        else:
            textual["body"] = path.name

        normalized = NormalizedAssetMetadata(
            asset_id=asset.id,
            path=asset.path,
            media_type=asset.media_type,
            mime_type=asset.mime_type,
            hashes={"sha256": asset.sha256},
            existing_metadata=asset.existing_metadata,
            technical=metadata,
            textual=textual,
            timelines=[TimelineSegment.model_validate(segment) for segment in timelines],
            provenance=[
                ProvenanceRecord(
                    source="file",
                    path=asset.path,
                    extractor=result.extractor_name if "result" in locals() else "fallback",
                )
            ],
            processing_history=[
                ProcessingRecord(
                    step="normalize",
                    status="completed",
                    details={"path": asset.path},
                )
            ],
        )
        asset.normalized_metadata = normalized.model_dump(mode="json")
        asset.search_document = flatten_text([asset.path, asset.normalized_metadata])
        asset.status = "normalized"
        await session.execute(text("DELETE FROM asset_fts WHERE asset_id = :asset_id"), {"asset_id": asset.id})
        await session.execute(
            text("INSERT INTO asset_fts(asset_id, content) VALUES (:asset_id, :content)"),
            {"asset_id": asset.id, "content": asset.search_document},
        )
        await session.commit()
        return normalized


async def list_assets(session_factory: async_sessionmaker[AsyncSession], limit: int = 100) -> list[MediaAsset]:
    async with session_factory() as session:
        result = await session.execute(select(MediaAsset).order_by(MediaAsset.created_at.desc()).limit(limit))
        return list(result.scalars().all())


async def search_assets(
    session_factory: async_sessionmaker[AsyncSession],
    query: str,
    media_type: str | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    async with session_factory() as session:
        params: dict[str, Any] = {"query": query, "limit": limit}
        sql = """
        SELECT media_assets.id, media_assets.path, media_assets.normalized_metadata
        FROM asset_fts
        JOIN media_assets ON media_assets.id = asset_fts.asset_id
        WHERE asset_fts.content MATCH :query
        """
        if media_type:
            sql += " AND media_assets.media_type = :media_type"
            params["media_type"] = media_type
        sql += " LIMIT :limit"
        rows = (await session.execute(text(sql), params)).all()
        return [
            {
                "asset_id": row[0],
                "path": row[1],
                "score": 1.0,
                "snippet": query,
                "metadata": cast(
                    dict[str, Any],
                    row[2] if isinstance(row[2], dict) else json.loads(row[2] or "{}"),
                ),
            }
            for row in rows
        ]
