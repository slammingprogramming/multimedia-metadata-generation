from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mmmeta.core.utils import flatten_text
from mmmeta.extractors.base import ExtractorResult


def map_known_schema(data: dict[str, Any]) -> dict[str, Any]:
    if {"fulltitle", "uploader", "duration"} <= data.keys():
        return {"youtube": data}
    if "segments" in data and "text" in data:
        return {"whisper": data}
    if "choices" in data:
        return {"openai_response": data}
    return {"custom_json": data}


def parse_json_metadata(path: Path) -> ExtractorResult:
    data = json.loads(path.read_text(encoding="utf-8"))
    mapped = map_known_schema(data if isinstance(data, dict) else {"value": data})
    return ExtractorResult(
        extractor_name="json_mapper",
        path=path,
        metadata=mapped,
        search_text=flatten_text([mapped]),
    )

