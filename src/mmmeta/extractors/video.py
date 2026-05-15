from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from mmmeta.extractors.base import ExtractorResult


def _run_json_command(command: list[str]) -> dict[str, Any] | None:
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    try:
        loaded = json.loads(result.stdout)
    except json.JSONDecodeError:
        return None
    return loaded if isinstance(loaded, dict) else {"value": loaded}


def parse_video(path: Path) -> ExtractorResult:
    metadata: dict[str, Any] = {
        "video": {
            "container": path.suffix.lower().lstrip("."),
            "ffprobe": None,
            "mediainfo": None,
        }
    }
    if shutil.which("ffprobe"):
        metadata["video"]["ffprobe"] = _run_json_command(
            [
                "ffprobe",
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(path),
            ]
        )
    sidecar = path.with_suffix(path.suffix + ".ffprobe.json")
    if sidecar.exists():
        metadata["video"]["ffprobe_sidecar"] = json.loads(sidecar.read_text(encoding="utf-8"))
    return ExtractorResult(
        extractor_name="video_parser",
        path=path,
        metadata=metadata,
        search_text=f"{path.name} {metadata['video']['container']}",
    )

