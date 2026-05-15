from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from mmmeta.schemas.jobs import JobRead
from mmmeta.schemas.metadata import NormalizedAssetMetadata


class HealthResponse(BaseModel):
    status: str
    database: str
    queue_depth: int


class IngestRequest(BaseModel):
    paths: list[str]
    recursive: bool = True
    enqueue: bool = True


class SearchRequest(BaseModel):
    query: str
    media_type: str | None = None
    limit: int = 20
    semantic: bool = False


class SearchResult(BaseModel):
    asset_id: str
    path: str
    score: float
    snippet: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class AssetRead(BaseModel):
    id: str
    path: str
    sha256: str
    mime_type: str
    media_type: str
    size_bytes: int
    status: str
    normalized_metadata: NormalizedAssetMetadata | dict[str, Any]


class ProviderPayload(BaseModel):
    provider_name: str
    prompt: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ProviderResponse(BaseModel):
    provider_name: str
    model_name: str
    content: str
    usage: dict[str, Any] = Field(default_factory=dict)


class JobSubmissionResponse(BaseModel):
    job: JobRead

