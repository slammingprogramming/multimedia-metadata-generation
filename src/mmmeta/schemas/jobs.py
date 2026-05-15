from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class JobCreate(BaseModel):
    kind: str = "pipeline"
    pipeline_name: str
    payload: dict[str, Any] = Field(default_factory=dict)
    priority: int = 100
    max_retries: int = 3


class JobRead(BaseModel):
    id: str
    kind: str
    pipeline_name: str
    status: str
    priority: int
    payload_json: dict[str, Any]
    result_json: dict[str, Any]
    error_text: str | None
    retry_count: int
    max_retries: int
    cancel_requested: bool
    scheduled_at: datetime | None
    started_at: datetime | None
    finished_at: datetime | None


class JobEventRead(BaseModel):
    id: str
    event_type: str
    level: str
    message: str
    payload_json: dict[str, Any]
    created_at: datetime

