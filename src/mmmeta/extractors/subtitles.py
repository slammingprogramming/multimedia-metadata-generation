from __future__ import annotations

import re
from pathlib import Path

from mmmeta.core.utils import flatten_text
from mmmeta.extractors.base import ExtractorResult

TIMESTAMP_RE = re.compile(
    r"(?P<start>\d{2}:\d{2}:\d{2}[,\.]\d{3})\s+-->\s+(?P<end>\d{2}:\d{2}:\d{2}[,\.]\d{3})"
)


def _parse_timestamp(value: str) -> float:
    normalized = value.replace(",", ".")
    hours, minutes, seconds = normalized.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def parse_srt(text: str) -> list[dict[str, object]]:
    segments: list[dict[str, object]] = []
    blocks = re.split(r"\n\s*\n", text.strip())
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        timestamp_line = next((line for line in lines if "-->" in line), None)
        if timestamp_line is None:
            continue
        match = TIMESTAMP_RE.search(timestamp_line)
        if not match:
            continue
        payload = [line for line in lines if line != timestamp_line and not line.isdigit()]
        segments.append(
            {
                "start_seconds": _parse_timestamp(match.group("start")),
                "end_seconds": _parse_timestamp(match.group("end")),
                "text": " ".join(payload),
                "speaker": None,
                "labels": [],
                "metadata": {},
            }
        )
    return segments


def parse_vtt(text: str) -> list[dict[str, object]]:
    cleaned = text.replace("WEBVTT", "").strip()
    return parse_srt(cleaned)


def parse_ass(text: str) -> list[dict[str, object]]:
    segments: list[dict[str, object]] = []
    for line in text.splitlines():
        if not line.startswith("Dialogue:"):
            continue
        parts = line.split(",", 9)
        if len(parts) < 10:
            continue
        start = _parse_timestamp(parts[1] + "0" if len(parts[1].split(".")[-1]) == 2 else parts[1])
        end = _parse_timestamp(parts[2] + "0" if len(parts[2].split(".")[-1]) == 2 else parts[2])
        segments.append(
            {
                "start_seconds": start,
                "end_seconds": end,
                "text": parts[9].replace("\\N", " "),
                "speaker": None,
                "labels": [],
                "metadata": {"style": parts[3]},
            }
        )
    return segments


def parse_subtitle_file(path: Path) -> ExtractorResult:
    text = path.read_text(encoding="utf-8", errors="ignore")
    suffix = path.suffix.lower()
    if suffix == ".srt":
        segments = parse_srt(text)
    elif suffix == ".vtt":
        segments = parse_vtt(text)
    elif suffix == ".ass":
        segments = parse_ass(text)
    else:
        segments = []
    chunk_text = " ".join(str(segment["text"]) for segment in segments if segment.get("text"))
    metadata = {
        "subtitle": {
            "segment_count": len(segments),
            "language": "unknown",
            "segments": segments,
        }
    }
    return ExtractorResult(
        extractor_name="subtitle_parser",
        path=path,
        metadata=metadata,
        search_text=flatten_text([chunk_text]),
        timelines=segments,
    )

