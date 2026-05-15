from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class ExtractorResult:
    extractor_name: str
    path: Path
    metadata: dict[str, Any] = field(default_factory=dict)
    search_text: str = ""
    timelines: list[dict[str, Any]] = field(default_factory=list)

