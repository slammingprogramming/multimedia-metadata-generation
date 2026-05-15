from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from mmmeta.extractors.subtitles import parse_subtitle_file


def load_legacy_context(video_path: Path) -> dict[str, object]:
    info_path = video_path.with_suffix(".info.json")
    if info_path.exists():
        return cast(dict[str, object], json.loads(info_path.read_text(encoding="utf-8")))
    return {}


def subtitle_context_for_video(video_path: Path) -> dict[str, object]:
    candidates = [
        video_path.with_suffix(".en.srt"),
        video_path.with_suffix(".srt"),
        video_path.with_suffix(".vtt"),
    ]
    subtitle_path = next((path for path in candidates if path.exists()), None)
    if subtitle_path is None:
        return {"subtitle": None, "legacy_context": load_legacy_context(video_path)}
    result = parse_subtitle_file(subtitle_path)
    return {"subtitle": result.metadata, "legacy_context": load_legacy_context(video_path)}
