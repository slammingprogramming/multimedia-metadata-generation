from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ProvenanceRecord(BaseModel):
    source: str
    path: str | None = None
    extractor: str | None = None
    provider: str | None = None
    model: str | None = None
    confidence: float | None = None
    timestamp: datetime | None = None


class TimelineSegment(BaseModel):
    start_seconds: float
    end_seconds: float
    text: str | None = None
    speaker: str | None = None
    labels: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EmbeddingReference(BaseModel):
    record_id: str | None = None
    provider_name: str
    model_name: str
    dimension: int
    reference_type: str
    reference_id: str


class GenerationRecord(BaseModel):
    kind: str
    provider: str
    model: str
    prompt: str | None = None
    output: dict[str, Any] = Field(default_factory=dict)
    cost_estimate: float | None = None
    created_at: datetime | None = None


class ProcessingRecord(BaseModel):
    step: str
    status: str
    duration_ms: int | None = None
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime | None = None


class NormalizedAssetMetadata(BaseModel):
    schema_version: str = "1.0.0"
    asset_id: str | None = None
    path: str
    media_type: str
    mime_type: str
    hashes: dict[str, str] = Field(default_factory=dict)
    existing_metadata: dict[str, Any] = Field(default_factory=dict)
    technical: dict[str, Any] = Field(default_factory=dict)
    textual: dict[str, Any] = Field(default_factory=dict)
    ai_generated: dict[str, Any] = Field(default_factory=dict)
    timelines: list[TimelineSegment] = Field(default_factory=list)
    embeddings: list[EmbeddingReference] = Field(default_factory=list)
    provenance: list[ProvenanceRecord] = Field(default_factory=list)
    generation_history: list[GenerationRecord] = Field(default_factory=list)
    processing_history: list[ProcessingRecord] = Field(default_factory=list)
    relationships: list[dict[str, Any]] = Field(default_factory=list)
    audit_log: list[dict[str, Any]] = Field(default_factory=list)

