from __future__ import annotations

from typing import Any

from sqlalchemy import select

from mmmeta.api.services.assets import extract_and_normalize_asset
from mmmeta.core.application import AppContext
from mmmeta.core.utils import flatten_text
from mmmeta.exporters.formats import export_json
from mmmeta.models.entities import Job, MediaAsset
from mmmeta.pipelines.graph import PipelineRegistry
from mmmeta.schemas.metadata import (
    EmbeddingReference,
    GenerationRecord,
    ProcessingRecord,
    TimelineSegment,
)


async def stage_extract(context: AppContext, job: Job) -> dict[str, object]:
    payload = job.payload_json
    asset_id = str(payload["asset_id"])
    normalized = await extract_and_normalize_asset(context, asset_id)
    return {"asset_id": asset_id, "timelines": len(normalized.timelines)}


async def stage_semantic_chunks(context: AppContext, job: Job) -> dict[str, object]:
    asset_id = str(job.payload_json["asset_id"])
    async with context.session_factory() as session:
        asset = (await session.execute(select(MediaAsset).where(MediaAsset.id == asset_id))).scalar_one()
        normalized = dict(asset.normalized_metadata)
        transcript = flatten_text([normalized.get("textual", {}), normalized.get("technical", {})])
        words = transcript.split()
        chunks = [" ".join(words[index : index + 80]) for index in range(0, len(words), 80)] or [asset.path]
        normalized.setdefault("textual", {})["semantic_chunks"] = chunks
        normalized.setdefault("processing_history", []).append(
            ProcessingRecord(step="semantic_chunking", status="completed").model_dump(mode="json")
        )
        asset.normalized_metadata = normalized
        await session.commit()
        return {"chunk_count": len(chunks)}


async def stage_summarize(context: AppContext, job: Job) -> dict[str, object]:
    asset_id = str(job.payload_json["asset_id"])
    async with context.session_factory() as session:
        asset = (await session.execute(select(MediaAsset).where(MediaAsset.id == asset_id))).scalar_one()
        normalized = dict(asset.normalized_metadata)
        prompt = flatten_text([normalized.get("textual", {}), normalized.get("technical", {}), asset.path])
        response = await context.providers.chat_with_fallback(prompt, preferred="heuristic", metadata=normalized)
        normalized.setdefault("ai_generated", {})["summary"] = response["content"]
        normalized.setdefault("generation_history", []).append(
            GenerationRecord(
                kind="summary",
                provider=str(response["provider_name"]),
                model=str(response["model_name"]),
                output={"summary": response["content"]},
            ).model_dump(mode="json")
        )
        asset.normalized_metadata = normalized
        await session.commit()
        return {"summary_length": len(str(response["content"]))}


async def stage_scene_analysis(context: AppContext, job: Job) -> dict[str, object]:
    asset_id = str(job.payload_json["asset_id"])
    async with context.session_factory() as session:
        asset = (await session.execute(select(MediaAsset).where(MediaAsset.id == asset_id))).scalar_one()
        normalized = dict(asset.normalized_metadata)
        timelines = normalized.get("timelines", [])
        scenes = []
        for index, chunk in enumerate(timelines[:20]):
            start = float(chunk.get("start_seconds", index * 30.0))
            end = float(chunk.get("end_seconds", start + 30.0))
            scenes.append(
                TimelineSegment(
                    start_seconds=start,
                    end_seconds=end,
                    text=f"Scene {index + 1}",
                    labels=["scene"],
                    metadata={"source": "heuristic"},
                ).model_dump(mode="json")
            )
        normalized.setdefault("ai_generated", {})["scenes"] = scenes
        asset.normalized_metadata = normalized
        await session.commit()
        return {"scene_count": len(scenes)}


async def stage_embeddings(context: AppContext, job: Job) -> dict[str, object]:
    asset_id = str(job.payload_json["asset_id"])
    async with context.session_factory() as session:
        asset = (await session.execute(select(MediaAsset).where(MediaAsset.id == asset_id))).scalar_one()
        normalized = dict(asset.normalized_metadata)
        texts = normalized.get("textual", {}).get("semantic_chunks") or [asset.search_document or asset.path]
        vectors = await context.providers.embeddings([str(text) for text in texts], preferred="heuristic")
        refs: list[dict[str, Any]] = []
        for index, vector in enumerate(vectors):
            record_id = await context.vector_store.upsert(
                asset_id=asset.id,
                reference_type="chunk",
                reference_id=f"{asset.id}:chunk:{index}",
                content=str(texts[index]),
                vector=vector,
                provider_name="heuristic",
                model_name="heuristic-v1",
            )
            refs.append(
                EmbeddingReference(
                    record_id=record_id,
                    provider_name="heuristic",
                    model_name="heuristic-v1",
                    dimension=len(vector),
                    reference_type="chunk",
                    reference_id=f"{asset.id}:chunk:{index}",
                ).model_dump(mode="json")
            )
        normalized["embeddings"] = refs
        asset.normalized_metadata = normalized
        await session.commit()
        return {"embedding_count": len(refs)}


async def stage_export(context: AppContext, job: Job) -> dict[str, object]:
    asset_id = str(job.payload_json["asset_id"])
    async with context.session_factory() as session:
        asset = (await session.execute(select(MediaAsset).where(MediaAsset.id == asset_id))).scalar_one()
        output_path = context.settings.storage.export_root / f"{asset.id}.normalized.json"
        export_json(output_path, [dict(asset.normalized_metadata)])
        return {"export_path": str(output_path)}


def create_builtin_registry() -> PipelineRegistry:
    registry = PipelineRegistry()
    registry.register_stage("extract_metadata", stage_extract)
    registry.register_stage("semantic_chunking", stage_semantic_chunks)
    registry.register_stage("llm_summarization", stage_summarize)
    registry.register_stage("scene_analysis", stage_scene_analysis)
    registry.register_stage("embedding_generation", stage_embeddings)
    registry.register_stage("json_export", stage_export)

    registry.register_pipeline(
        "default",
        "Normalize assets, generate chunks, summaries, embeddings, and exports",
        ["extract_metadata", "semantic_chunking", "llm_summarization", "scene_analysis", "embedding_generation", "json_export"],
    )
    registry.register_pipeline("media_ingest", "Ingest metadata only", ["extract_metadata"])
    registry.register_pipeline("metadata_extraction", "Metadata extraction only", ["extract_metadata"])
    registry.register_pipeline("subtitle_parsing", "Subtitle parsing and chunking", ["extract_metadata", "semantic_chunking"])
    registry.register_pipeline("ocr_extraction", "OCR metadata reuse through extraction stage", ["extract_metadata"])
    registry.register_pipeline("whisper_transcription", "Whisper sidecar normalization", ["extract_metadata", "semantic_chunking"])
    registry.register_pipeline("translation", "Summary-first translation context", ["extract_metadata", "llm_summarization"])
    registry.register_pipeline("scene_analysis", "Heuristic scene analysis", ["extract_metadata", "scene_analysis"])
    registry.register_pipeline("embedding_generation", "Embeddings only", ["extract_metadata", "semantic_chunking", "embedding_generation"])
    registry.register_pipeline("semantic_chunking", "Chunk textual data", ["extract_metadata", "semantic_chunking"])
    registry.register_pipeline("llm_summarization", "Generate derivative summaries", ["extract_metadata", "semantic_chunking", "llm_summarization"])
    registry.register_pipeline("metadata_normalization", "Normalize metadata only", ["extract_metadata"])
    registry.register_pipeline("json_export", "Export normalized JSON", ["extract_metadata", "json_export"])
    registry.register_pipeline("vector_indexing", "Build vector index entries", ["extract_metadata", "semantic_chunking", "embedding_generation"])
    registry.register_pipeline("search_indexing", "Prepare search document", ["extract_metadata"])
    registry.register_pipeline("deduplication", "Hash-based deduplication", ["extract_metadata"])
    registry.register_pipeline("thumbnail_generation", "Metadata preparation for thumbnails", ["extract_metadata"])
    registry.register_pipeline("frame_extraction", "Metadata preparation for frame extraction", ["extract_metadata"])
    registry.register_pipeline("dataset_export", "Normalized export pipeline", ["extract_metadata", "semantic_chunking", "json_export"])
    return registry
