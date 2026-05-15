from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class StorageSettings(BaseModel):
    artifact_root: Path = Path("./data/artifacts")
    export_root: Path = Path("./data/exports")


class ProviderSettings(BaseModel):
    default_provider: str = "openai"
    request_timeout_seconds: int = 120
    max_concurrency: int = 4
    fallback_chain: list[str] = Field(default_factory=list)


class SecuritySettings(BaseModel):
    api_keys: list[str] = Field(default_factory=lambda: ["dev-key"])
    jwt_secret: str | None = None
    jwt_algorithm: str = "HS256"
    rate_limit_per_minute: int = 120


class QueueSettings(BaseModel):
    poll_interval_seconds: float = 1.0
    max_parallel_jobs: int = 2
    default_max_retries: int = 3


class IngestSettings(BaseModel):
    supported_extensions: list[str] = Field(
        default_factory=lambda: [
            ".mp4",
            ".mkv",
            ".mov",
            ".webm",
            ".avi",
            ".mp3",
            ".flac",
            ".wav",
            ".m4a",
            ".png",
            ".jpg",
            ".jpeg",
            ".gif",
            ".webp",
            ".json",
            ".srt",
            ".vtt",
            ".ass",
            ".txt",
            ".yaml",
            ".csv",
            ".xml",
            ".html",
            ".pdf",
        ]
    )


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MMMETA_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    app_name: str = "MMMeta"
    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///./data/mmmeta.db"
    plugin_paths: list[Path] = Field(default_factory=lambda: [Path("./plugins")])
    storage: StorageSettings = Field(default_factory=StorageSettings)
    providers: ProviderSettings = Field(default_factory=ProviderSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    queue: QueueSettings = Field(default_factory=QueueSettings)
    ingest: IngestSettings = Field(default_factory=IngestSettings)


def _load_yaml(path: Path | None) -> dict[str, Any]:
    if path is None or not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}
    if not isinstance(loaded, dict):
        raise ValueError(f"Configuration file must contain a mapping: {path}")
    return loaded


def _coerce_env_value(value: str) -> Any:
    try:
        parsed = yaml.safe_load(value)
    except Exception:
        return value
    return value if parsed is None else parsed


def _merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge_dicts(merged[key], value)
        else:
            merged[key] = value
    return merged


def _load_env_overrides() -> dict[str, Any]:
    overrides: dict[str, Any] = {}
    prefix = "MMMETA_"
    for key, value in os.environ.items():
        if not key.startswith(prefix):
            continue
        path = key.removeprefix(prefix).lower().split("__")
        cursor = overrides
        for part in path[:-1]:
            child = cursor.get(part)
            if not isinstance(child, dict):
                child = {}
                cursor[part] = child
            cursor = child
        cursor[path[-1]] = _coerce_env_value(value)
    return overrides


@lru_cache(maxsize=4)
def load_settings(config_path: str | Path | None = None) -> Settings:
    path = Path(config_path) if config_path else Path("configs/default.yaml")
    data = _merge_dicts(_load_yaml(path), _load_env_overrides())
    settings = Settings.model_validate(data)
    settings.storage.artifact_root.mkdir(parents=True, exist_ok=True)
    settings.storage.export_root.mkdir(parents=True, exist_ok=True)
    return settings
