from __future__ import annotations

import contextlib
import wave
from pathlib import Path
from typing import Any

from mmmeta.extractors.base import ExtractorResult


def parse_audio(path: Path) -> ExtractorResult:
    metadata: dict[str, Any] = {
        "audio": {
            "duration_seconds": None,
            "sample_rate": None,
            "channels": None,
            "sample_width": None,
            "format": path.suffix.lower().lstrip("."),
        }
    }
    if path.suffix.lower() == ".wav":
        with contextlib.closing(wave.open(str(path), "rb")) as handle:
            frames = handle.getnframes()
            rate = handle.getframerate()
            metadata["audio"].update(
                {
                    "duration_seconds": frames / float(rate) if rate else None,
                    "sample_rate": rate,
                    "channels": handle.getnchannels(),
                    "sample_width": handle.getsampwidth(),
                }
            )
    return ExtractorResult(
        extractor_name="audio_parser",
        path=path,
        metadata=metadata,
        search_text=f"{path.name} {metadata['audio']['format']}",
    )

