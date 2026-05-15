from __future__ import annotations

import asyncio
import csv
import hashlib
import json
import mimetypes
from collections.abc import AsyncIterator, Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def utcnow() -> datetime:
    return datetime.now(tz=UTC)


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def guess_mime_type(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    return mime or "application/octet-stream"


def media_type_from_suffix(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in {".mp4", ".mkv", ".mov", ".webm", ".avi"}:
        return "video"
    if ext in {".mp3", ".flac", ".wav", ".m4a"}:
        return "audio"
    if ext in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
        return "image"
    if ext in {".srt", ".vtt", ".ass"}:
        return "subtitle"
    if ext in {".json", ".yaml", ".csv", ".xml", ".html", ".txt", ".pdf"}:
        return "document"
    return "binary"


async def iter_files(root: Path, extensions: set[str]) -> AsyncIterator[Path]:
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in extensions:
            yield path
            await asyncio.sleep(0)


def dumps_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def flatten_text(values: Iterable[Any]) -> str:
    parts: list[str] = []
    for value in values:
        if value is None:
            continue
        if isinstance(value, dict):
            parts.extend(flatten_text(value.values()).split())
        elif isinstance(value, list):
            parts.extend(flatten_text(value).split())
        else:
            parts.append(str(value))
    return " ".join(parts)


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    numerator: float = sum(float(a * b) for a, b in zip(left, right, strict=True))
    left_norm: float = sum(float(a * a) for a in left) ** 0.5
    right_norm: float = sum(float(b * b) for b in right) ** 0.5
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return numerator / (left_norm * right_norm)


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
