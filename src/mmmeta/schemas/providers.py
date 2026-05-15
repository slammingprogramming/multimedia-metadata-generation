from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ProviderCapabilities(BaseModel):
    chat: bool = True
    embeddings: bool = True
    streaming: bool = True
    vision: bool = False
    audio: bool = False


class ProviderConfig(BaseModel):
    name: str
    kind: str = "openai-compatible"
    base_url: str
    model: str
    api_key_env: str | None = None
    enabled: bool = True
    priority: int = 100
    config: dict[str, Any] = Field(default_factory=dict)
    capabilities: ProviderCapabilities = Field(default_factory=ProviderCapabilities)

